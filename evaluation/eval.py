import os
from dotenv import load_dotenv
from services.pdf_parser import extract_pages, create_chunks
from services.embeddings import generate_embeddings
from services.vector_store_chroma import store_chunks, search_chunks
from services.rag_service import retrieve_sources, answer_question_with_sources