# app/services/evaluator.py
import google.generativeai as genai
from app.config import GEMINI_API_KEY

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.5-flash")

def evaluate_answers(questions, answers):
    scored_results = []

    for idx, question in enumerate(questions):
        qid = f"q_{idx}"
        user_answer = answers.get(qid, "")

        prompt = f"""
        Evaluate the following answer:

        Question: {question}
        Answer: {user_answer}

        Score correctness 1–5.
        Score reasoning depth 1–5.
        Provide a short explanation.

        Output JSON in this format:
        {{
          "correctness": <int>,
          "reasoning": <int>,
          "explanation": "<text>"
        }}
        """

        try:
            response = model.generate_content(prompt)
            result = response.text
        except Exception as e:
            result = {"error": str(e)}

        scored_results.append({
            "question": question,
            "answer": user_answer,
            "evaluation": result
        })

    return scored_results
