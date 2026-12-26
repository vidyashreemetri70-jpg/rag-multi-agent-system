
from pathlib import Path
import chromadb


# ==========================================
# VECTOR DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

VECTOR_DB_PATH = BASE_DIR / "data" / "vector_store"

COLLECTION_NAME = "rag_documents"

_client = None
_collection = None


# ==========================================
# LAZY DATABASE INITIALIZATION
# ==========================================

def get_collection():

    global _client, _collection

    if _collection is None:

        VECTOR_DB_PATH.mkdir(
            parents=True,
            exist_ok=True
        )

        _client = chromadb.PersistentClient(
            path=str(VECTOR_DB_PATH)
        )

        _collection = _client.get_or_create_collection(
            name=COLLECTION_NAME
        )

    return _collection


# ==========================================
# ADD DOCUMENTS
# ==========================================

def add_documents(
    chunks,
    embeddings,
    document_name="unknown",
    file_type="unknown"
):

    if not chunks:
        return

    if len(chunks) != len(embeddings):
        raise ValueError(
            "Number of chunks and embeddings must match."
        )

    collection = get_collection()

    batch_size = 50

    for start in range(0, len(chunks), batch_size):

        batch_chunks = chunks[start:start + batch_size]

        batch_embeddings = embeddings[start:start + batch_size]

        ids = []
        metadatas = []

        for i in range(start, start + len(batch_chunks)):

            ids.append(
                f"{document_name}_{i}"
            )

            metadatas.append(
                {
                    "document_name": document_name,
                    "file_type": file_type,
                    "chunk_id": i,
                    "citation_id": f"{document_name}#chunk-{i}"
                }
            )

        collection.upsert(
            ids=ids,
            documents=batch_chunks,
            embeddings=batch_embeddings,
            metadatas=metadatas
        )


# ==========================================
# SEARCH DOCUMENTS
# ==========================================

def search_documents(
    query_embedding,
    n_results=3
):

    collection = get_collection()

    total_documents = collection.count()

    if total_documents == 0:
        return {
            "ids": [[]],
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]]
        }

    results = collection.query(
        query_embeddings=[
            query_embedding
        ],

        n_results=min(
            n_results,
            total_documents
        ),

        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    return results


# ==========================================
# DATABASE STATISTICS
# ==========================================

def get_vector_store_count():

    collection = get_collection()

    return collection.count()
