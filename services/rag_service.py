from services.vector_store_chroma import search_chunks
from services.llm_service import answer_question

def retrieve_sources(query, document_id):
    # retrieve relevant document chunks from the vector store
    results = search_chunks(query, document_id)

    sources = []

    ids = results['ids'][0]
    documents = results['documents'][0]
    metadatas = results['metadatas'][0]

    for chunk_id, text, metadata in zip(ids, documents, metadatas):
        if not text or not text.strip():
            continue  # skip empty or whitespace-only text

        metadata = metadata or {}

        sources.append({
            'source_id': f'S{len(sources) + 1}',
            'chunk_id': chunk_id,
            'text': text,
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
                'text': source['text']
            }
            for source in sources
        ]
    }
