import os
from dotenv import load_dotenv
import anthropic
from werkzeug.utils import secure_filename
from pathlib import Path
import random
import pandas as pd
import json
from services.pdf_parser import extract_pages, create_chunks
# from services.embeddings import generate_embeddings
# from services.vector_store_chroma import store_chunks, search_chunks
# from services.rag_service import retrieve_sources, answer_question_with_sources

load_dotenv()
PROMTPS_DIR = Path(__file__).parent / "prompts"
client = anthropic.Anthropic(timeout=120)

def load_prompt(filename: str):
    return (PROMTPS_DIR / filename).read_text(encoding="utf-8")

QA_generation_prompt = load_prompt("generation.md")
N_GENERATIONS = 150

question_groundedness_critique_prompt = load_prompt("groundedness.md")

question_relevance_critique_prompt = load_prompt("relevance.md")

question_standalone_critique_prompt = load_prompt("standalone.md")

def call_llm(message, model="claude-haiku-5-5", system=None):
    params = {
        "model": model,
        "max_tokens" : 2000,
        "messages": [{
            "role": "user",
            "content": message
        }]
    }

    if system:
        params["system"] = system
    try:
        response = client.messages.create(**params)
        text = ''.join(block.text for block in response.content if block.type == "text").strip()
    except anthropic.APIError as e:
            print("Something went wrong calling the model")
    if not text:
        raise RuntimeError("No text returned from model")
    return text

filename = "HerdBehavioranditsEffect.pdf"
path = os.path.join("evaluation", filename)
outputs = []

try:
    pages = extract_pages(path)

    chunks = create_chunks(pages, 0, filename)

    print(f"Generating {N_GENERATIONS} QA pairs from the document")
    for sampled_context in random.sample(chunks, N_GENERATIONS):
        output_QA_couple = call_llm(
            message=f"Context: {sampled_context["text"]}",
            model="claude-sonnet-5-6",
            system=QA_generation_prompt
            )

        try:
            question = output_QA_couple.split("Factoid question: ")[-1].split("\n")[0]
            answer = output_QA_couple.split("Answer: ")[-1]
            assert len(answer) < 300, "Answer is too long"
            outputs.append(
                {
                    "context": sampled_context["text"],
                    "question": question,
                    "answer": answer,
                    "source": f"Page: {sampled_context["metadata"]["page_number"]}"
                }
            )
        except:
            continue

    print("Generating critique for each QA couple")
    for output in outputs:
        evaluations = {
            "groundedness": call_llm(
                message=f"Context: {output["context"]}\n\nQuestion: {output["question"]}",
                model="claude-sonnet-5-6",
                system=question_groundedness_critique_prompt),
            "relevance": call_llm(
                message=f"Question: {output["question"]}",
                system=question_relevance_critique_prompt
            ),
            "standalone": call_llm(
                message=f"Question: {output["question"]}",
                system=question_standalone_critique_prompt
            )
        }
        
        try:
            for criterion, evaluation in evaluations.items():
                score, eval = (
                    int(evaluation.split("total_rating: ")[-1].strip()),
                    evaluation.split("total_rating: ")[-2].split("evaluation: ")[1],
                )
                output.update(
                    {
                        f"{criterion}_score": score,
                        f"{criterion}_eval": eval,
                    }
                )
        except Exception as e:
            continue

    pd.set_option("display.max_colwidth", None)
    generated_questions = pd.DataFrame(outputs)

    print("Evaluation dataset before filtering:")
    print(generated_questions.shape)

    filtered_questions = generated_questions.loc[
        (generated_questions["groundedness_score"] >= 4)
        & (generated_questions["relevance_score"] >= 4)
        & (generated_questions["standalone_score"] >= 4)
    ]

    print("=" * 20)
    print("Evaluation dataset after filtering:")
    print(filtered_questions.shape)

    output_path = os.path.join("evaluation/QA_Sets", "evaluation_dataset.json")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    print(f"Saving evaluation dataset to {output_path}")
    filtered_questions.to_json(output_path, orient="records", force_ascii=False)
except Exception as e:
    print(f"Error: {e}")
