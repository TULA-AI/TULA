from pymilvus import connections, Collection
from .config import MILVUS_HOST, MILVUS_PORT, COLLECTION_NAME

def get_milvus_connection():
    connections.connect("default", host=MILVUS_HOST, port=MILVUS_PORT)
    return Collection(COLLECTION_NAME)

from pymilvus import connections, Collection
from sentence_transformers import SentenceTransformer

def search_similar_docs(collection_name, query_text, top_k=5):
    connections.connect("default", host="localhost", port="19530")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embedding = model.encode(query_text).tolist()
    
    collection = Collection(collection_name)
    collection.load()

    search_params = {"metric_type": "L2", "params": {"nprobe": 10}}  # ✅ force L2 to match index
    results = collection.search(
        data=[embedding],
        anns_field="embedding",
        param=search_params,
        limit=top_k,
        output_fields=["text"],
    )

    hits = [hit.entity.get("text") for hit in results[0]]
    return hits
