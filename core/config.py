import os
from dotenv import load_dotenv
load_dotenv()

MILVUS_HOST = "localhost"
MILVUS_PORT = "19530"
COLLECTION_NAME = "sql_questions_v1"  # or hsoml_book_v1


GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_PARSER_MODEL = "gemini-2.5-flash"
GEMINI_GENERATOR_MODEL = "gemini-2.5-flash"
GEMINI_EVALUATOR_MODEL = "gemini-2.5-flash"

# Email Configuration
EMAIL_HOST = os.getenv("EMAIL_HOST")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", 587))
EMAIL_USERNAME = os.getenv("EMAIL_USERNAME")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_SENDER = os.getenv("EMAIL_SENDER", "no-reply@example.com")
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True").lower() == "true"

# HR Authentication
HR_USERNAME = os.getenv("HR_USERNAME", "admin")
HR_PASSWORD = os.getenv("HR_PASSWORD", "admin123")

# Test Configuration
MAX_QUESTIONS = 5

