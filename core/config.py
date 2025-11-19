import os
from dotenv import load_dotenv
load_dotenv()

MILVUS_HOST = "localhost"
MILVUS_PORT = "19530"
COLLECTION_NAME = "sql_questions_v1"  # or hsoml_book_v1


GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
