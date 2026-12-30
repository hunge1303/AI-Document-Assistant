import os
from dotenv import load_dotenv
import anthropic
from werkzeug.utils import secure_filename
import random
from services.pdf_parser import extract_pages, create_chunks
# from services.embeddings import generate_embeddings
# from services.vector_store_chroma import store_chunks, search_chunks
# from services.rag_service import retrieve_sources, answer_question_with_sources

load_dotenv()
client = anthropic.Anthropic(timeout=120)
QA_generation_prompt = """
Your task is to write a factoid question and an answer given a context.
Your factoid question should be answerable with a specific, concise piece of factual information from the context.
Your factoid question should be formulated in the same style as questions users could ask in a search engine.
This means that your factoid question MUST NOT mention something like "according to the passage" or "context".

Provide your answer as follows:

Output:::
Factoid question: (your factoid question)
Answer: (your answer to the factoid question)

Now here is the context.

Context: {context}\n
Output:::
"""
N_GENERATIONS = 2


def call_llm(message):
    model = "claude-opus-5-6"
    try:
        response = client.messages.create(
            model=model,
            max_tokens=2000,
            messages=[{
                "role": "user",
                "content": message
            }]
        )
        text = ''.join(block.text for block in response.content if block.type == "text").strip()
        if not text:
            raise RuntimeError("No text returned from model")
    except anthropic.APIError as e:
        print("Something went wrong calling the model")
    return text

filename = "HerdBehavioranditsEffect.pdf"
path = os.path.join("evaluation", filename)
outputs = []

try:
    pages = extract_pages(path)

    chunks = create_chunks(pages, 0, filename)
    
    for sampled_context in random.sample(chunks, N_GENERATIONS):
        output_QA_couple = call_llm(QA_generation_prompt.format(context=sampled_context["text"]))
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
    if outputs:
        print(outputs[0])
except Exception as e:
    print(f"Error: {e}")
