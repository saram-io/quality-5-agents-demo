import os
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"
_model = None

def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model

def get_qdrant():
    url = os.getenv("QDRANT_URL", "http://localhost:6333")
    return QdrantClient(url=url)

def ensure_collection(client, name="quality_kb", dim=384):
    from qdrant_client.models import VectorParams, Distance
    try:
        client.get_collection(name)
    except:
        client.create_collection(collection_name=name, vectors_config=VectorParams(size=dim, distance=Distance.COSINE))

def search_qdrant(query: str, top_k=5, filter_type=None):
    client = get_qdrant()
    model = get_model()
    emb = model.encode([query]).tolist()[0]
    q_filter = None
    if filter_type:
        from qdrant_client.models import Filter, FieldCondition, MatchValue
        q_filter = Filter(must=[FieldCondition(key="type", match=MatchValue(value=filter_type))])
    results = client.search(collection_name="quality_kb", query_vector=emb, query_filter=q_filter, limit=top_k, with_payload=True)
    return [{"text": r.payload.get("text",""), "metadata": r.payload, "score": r.score} for r in results]
