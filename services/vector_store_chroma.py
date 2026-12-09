import chromadb
from services.embeddings import generate_embeddings

client = chromadb.PersistentClient(path="data/chroma")

collection = client.get_or_create_collection(
    name="document_chunks",
    configuration={'hnsw': {'space': 'cosine'}}
)

def store_chunks(chunks):
    if not chunks:
        return
    
    texts = [chunk['text'] for chunk in chunks]

    embeddings = generate_embeddings(texts)

    collection.add(
        ids=[chunk['chunk_id'] for chunk in chunks],
        documents=texts,
        embeddings=embeddings.tolist(),
        metadatas=[chunk['metadata'] for chunk in chunks]
    )

def search_chunks(query, document_id, n_results=8):
    query_embedding = generate_embeddings([query])[0]

    results = collection.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=n_results,
        where={'document_id': document_id},
        include=['documents', 'metadatas', 'distances']
    )

    return results