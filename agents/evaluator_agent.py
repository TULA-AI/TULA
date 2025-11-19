import google.generativeai as genai
from core.config import GEMINI_API_KEY

genai.configure(api_key=GEMINI_API_KEY)

def evaluate_answer(question, answer, reference_context):
    prompt = f"""
    Evaluate the following candidate answer for accuracy, reasoning quality, and depth.

    Question: {question}
    Candidate Answer: {answer}
    Reference Context: {reference_context}

    Output: JSON with fields:
    - score (0-10)
    - explanation
    """
    model = genai.GenerativeModel("gemini-1.5-flash")
    response = model.generate_content(prompt)
    return response.text
