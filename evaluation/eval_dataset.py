import os
from dotenv import load_dotenv
import anthropic
from werkzeug.utils import secure_filename
from pathlib import Path
import random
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
N_GENERATIONS = 2

question_groundedness_critique_prompt = load_prompt("groundedness.md")

question_relevance_critique_prompt = load_prompt("relevance.md")

question_standalone_critique_prompt = load_prompt("standalone.md")

def call_llm(message, model="claude-sonnet-5-6", system=None):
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
    
    for sampled_context in random.sample(chunks, N_GENERATIONS):
        output_QA_couple = call_llm(
            message=f"Context: {sampled_context["text"]}",
            system=QA_generation_prompt
            )
        print(output_QA_couple)

        try:
            question = output_QA_couple.split("Factoid question: ")[-1].split("\n")[0]
            print(f"Question: {question}")
            answer = output_QA_couple.split("Answer: ")[-1]
            print(f"Answer: {answer}")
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
except Exception as e:
    print(f"Error: {e}")
