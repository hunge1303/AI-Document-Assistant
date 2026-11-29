import numpy as np

def cosine_similarity(vec1, vec2):
    vec1 = np.asarray(vec1, dtype=float)
    vec2 = np.asarray(vec2, dtype=float)

    if vec1.shape != vec2.shape or vec1.ndim != 1 or vec2.ndim != 1:
        raise ValueError("Input vectors must be 1D and of the same shape.")

    magnitude1 = np.linalg.norm(vec1)
    magnitude2 = np.linalg.norm(vec2)

    if magnitude1 == 0 or magnitude2 == 0:
        raise ValueError("Input vectors must not be zero vectors.")

    dot_product = np.dot(vec1, vec2)

    cosine_sim = dot_product / (magnitude1 * magnitude2)
    return cosine_sim

def cosine_similarity_batch(query_embedding, chunk_embeddings):
    query = np.asarray(query_embedding, dtype=float)
    embeddings = np.asarray(chunk_embeddings, dtype=float)

    query_norm = np.linalg.norm(query)
    embeddings_norm = np.linalg.norm(embeddings, axis=1)

    if query_norm == 0 or np.any(embeddings_norm == 0):
        raise ValueError("Input vectors must not be zero vectors.")

    dot_products = embeddings @ query
    return dot_products / (embeddings_norm * query_norm)
    

def search_chunks(query_embedding, chunk_embeddings, top_k=5):
    """
    Search for the most similar chunks based on cosine similarity.
    """
    results = []

    for chunk in chunk_embeddings:
        similarity = cosine_similarity(query_embedding, chunk['embedding'])

        results.append({
            'chunk_id': chunk['chunk_id'],
            'similarity': float(similarity),
            'text': chunk['text'],
            'page_number': chunk['metadata']['page_number'],
        })

    #sort results by similarity in descending order
    results.sort(key=lambda x: x['similarity'], reverse=True)
    return results[:top_k]

def search_chunks_batch(query_embedding, chunk_embeddings, top_k=5):
    """
    Search for the most similar chunks based on cosine similarity using batch processing.
    """
    embeddings = np.array([chunk['embedding'] for chunk in chunk_embeddings])
    
    similarities = cosine_similarity_batch(query_embedding, embeddings)

    results = []
    for i, chunk in enumerate(chunk_embeddings):
        results.append({
            'chunk_id': chunk['chunk_id'],
            'similarity': float(similarities[i]),
            'text': chunk['text'],
            'page_number': chunk['metadata']['page_number'],
        })

    #sort results by similarity in descending order
    results.sort(key=lambda x: x['similarity'], reverse=True)
    print(f"Top {top_k} results: {results[:top_k]}")
    return results[:top_k]