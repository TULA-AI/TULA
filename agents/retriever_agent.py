# agents/retriever_agent.py
from core.milvus_client import get_milvus_connection, search_similar_docs
from sentence_transformers import SentenceTransformer

embedder = SentenceTransformer("all-MiniLM-L6-v2")

from core.milvus_client import search_similar_docs
from sentence_transformers import SentenceTransformer

def retrieve_domain_context(skills_text):
    """
    Retrieves top similar docs from Milvus for the given skill text.
    Ensures proper encoding type (string only).
    """
    collection_name = "hsoml_book_v1"  # or whichever you want to query

    # --- Ensure we are passing text, not vectors ---
    if isinstance(skills_text, list):
        skills_text = " ".join(map(str, skills_text))
    elif not isinstance(skills_text, str):
        skills_text = str(skills_text)

    print(f"[Retriever] Searching context for: {skills_text[:100]}...")
    return search_similar_docs(collection_name, skills_text)

