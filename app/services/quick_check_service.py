# app/services/quick_check_service.py
import google.generativeai as genai
from core.config import GEMINI_API_KEY, GEMINI_EVALUATOR_MODEL

# Configure the model (using the same evaluator model for now, can be changed to a faster one if needed)
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(GEMINI_EVALUATOR_MODEL)

def quick_check_answer(question: str, answer: str) -> str:
    """
    Performs a very fast, simple check on an answer to determine if it's a reasonable attempt.
    Returns 'good', 'bad', or 'neutral'.
    """
    if not answer or not answer.strip():
        return "bad" # No answer is a bad signal

    prompt = f"""
    Analyze the following interaction. Is the provided answer a reasonable attempt to answer the question?
    The answer does not need to be perfectly correct, but it should be on-topic and show some effort.

    Question: {question}
    Answer: {answer}

    Respond with ONLY one of the following words: 'good', 'bad', 'neutral'.
    - 'good': The answer is on-topic and seems like a genuine attempt.
    - 'bad': The answer is off-topic, nonsensical, or extremely brief with no substance.
    - 'neutral': It is unclear, or the answer is very short but could potentially be relevant.
    """

    try:
        response = model.generate_content(prompt)
        result = response.text.strip().lower()
        if result in ['good', 'bad', 'neutral']:
            return result
        return "neutral" # Default to neutral if the model response is unexpected
    except Exception as e:
        print(f"Error during quick check: {e}")
        return "neutral" # Default to neutral on error
