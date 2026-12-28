import os
import json
from services.vector_store_chroma import search_chunks
from services.llm_service import answer_question
from config import CHUNKS_FOLDER

CHUNKS_FOLDER = CHUNKS_FOLDER
FULL_DOC_CHAR_LIMIT = 10000

def load_all_chunks(document_id):
    path = os.path.join(CHUNKS_FOLDER, f'{document_id}.json')
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f).get('chunks', [])

def retrieve_sources(query, document_id, top_k=8):
    all_chunks = load_all_chunks(document_id)
    if not all_chunks:
        return []

    total_chars = sum(len(chunk.get('text', '')) for chunk in all_chunks)

    sources = []

    if total_chars <= FULL_DOC_CHAR_LIMIT:
        for chunk in all_chunks:
            sources.append({
                'source_id': len(sources) + 1,
                'chunk_id': chunk['chunk_id'],
                'text': chunk['text'],
                'snippet': chunk['metadata'].get('snippet', 'text'),
                'type': chunk['metadata'].get('type', 'text'),
                'filename': chunk['metadata'].get('filename', 'Unknown'),
                'page_number': chunk['metadata'].get('page_number', 'Unknown'),
            })
    else:
        #retrieve relevant document chunks from the vector store
        selected_chunks = search_chunks(query, document_id, n_results=top_k)

        ids = selected_chunks['ids'][0]
        documents = selected_chunks['documents'][0]
        metadatas = selected_chunks['metadatas'][0]

        for chunk_id, text, metadata in zip(ids, documents, metadatas):
            if not text or not text.strip():
                continue  # skip empty or whitespace-only text

            metadata = metadata or {}

            sources.append({
                'source_id': len(sources) + 1,
                'chunk_id': chunk_id,
                'text': text,
                'snippet': metadata.get('snippet', 'text'),
                'type': metadata.get('type', 'text'),
                'filename': metadata.get('filename', 'Unknown'),
                'page_number': metadata.get('page_number', 'Unknown'),
            })

    return sources

def answer_question_with_sources(question, document_id):
    # retrieve relevant document chunks from vector store
    sources = retrieve_sources(question, document_id)

    if not sources:
        return {
            'answer': "I couldn't find that in your documents.",
            'sources': []
        }

    answer = answer_question(question, sources)

    return {
        'answer': answer,
        'sources': [
            {
                'source_id': source['source_id'],
                'filename': source['filename'],
                'page_number': source['page_number'],
                'text': source['text'],
                'snippet': source['snippet'],
                'type': source['type']
            }
            for source in sources
        ]
    }
