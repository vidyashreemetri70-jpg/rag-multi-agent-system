
from app.embeddings import create_embeddings
from app.vector_store import search_documents


# ==========================================
# DOCUMENT RETRIEVAL
# ==========================================

def retrieve_documents(
    query,
    top_k=3,
    threshold=0.90
):

    query = str(query).strip()

    if not query:
        return {
            "documents": [],
            "metadatas": [],
            "distances": []
        }

    # ======================================
    # CREATE QUERY EMBEDDING
    # ======================================

    embeddings = create_embeddings([query])

    if not embeddings:
        return {
            "documents": [],
            "metadatas": [],
            "distances": []
        }

    query_embedding = embeddings[0]

    # ======================================
    # SEARCH VECTOR DATABASE
    # ======================================

    results = search_documents(
        query_embedding,
        n_results=top_k
    )

    if not results or not results.get("documents"):
        return {
            "documents": [],
            "metadatas": [],
            "distances": []
        }

    documents_result = results["documents"][0] or []
    metadatas_result = results["metadatas"][0] or []
    distances_result = results["distances"][0] or []

    # ======================================
    # FILTER RELEVANT RESULTS
    # ======================================

    documents = []
    metadatas = []
    distances = []

    for i, distance in enumerate(distances_result):

        if i >= len(documents_result):
            break

        if distance is None:
            continue

        if float(distance) <= threshold:

            documents.append(
                documents_result[i]
            )

            metadatas.append(
                metadatas_result[i]
                if i < len(metadatas_result)
                else {}
            )

            distances.append(
                float(distance)
            )

    # ======================================
    # RETURN RESULTS
    # ======================================

    return {
        "documents": documents,
        "metadatas": metadatas,
        "distances": distances
    }
