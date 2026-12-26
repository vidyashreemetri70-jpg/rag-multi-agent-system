
from fastembed import TextEmbedding

_model = None


def get_model():
    global _model

    if _model is None:
        _model = TextEmbedding(
            model_name="BAAI/bge-small-en-v1.5"
        )

    return _model


def create_embeddings(texts):
    if not texts:
        return []

    if isinstance(texts, str):
        texts = [texts]

    model = get_model()

    embeddings = model.embed(texts)

    return [embedding.tolist() for embedding in embeddings]
