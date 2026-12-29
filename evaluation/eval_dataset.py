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
N_GENERATIONS = 50


def call_llm(message):
    model = "claude-sonnet-5-6"
    try:
        response = client.messages.create(
            model=model,
            max_tokens=1000,
            messages={
                "role": "user",
                "content": message
            }
        )
    except anthropic.APIError as e:
        print("Something went wrong calling the model")
    return response.content[0].text

filename = "HerdBehavioranditsEffect.pdf"
path = os.path.join("evaluation", filename)
outputs = []

try:
    pages = extract_pages(path)

    chunks = create_chunks(pages, 0, filename)
    print(chunks[0])
    # for sampled_context in random.sample(chunks, N_GENERATIONS):
    #     output_QA_couple = call_llm(QA_generation_prompt.format(context=sampled_context.text))

    #     try:
    #         question = output_QA_couple.split("Factoid question: ")[-1].split("Answer: ")[0]
    #         answer = output_QA_couple.split("Answer: ")[-1]
    #         outputs.append(
    #             {
    #                 "context": sampled_context.text,
    #                 "question": question,
    #                 "answer": answer,
    #                 "source_doc": sampled_context.metadata["filename"]
    #             }
    #         )
    #     except:
    #         continue
except:
    print("Error")
