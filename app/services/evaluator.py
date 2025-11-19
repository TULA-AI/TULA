# app/services/evaluator.py
import google.generativeai as genai
from core.config import GEMINI_API_KEY, GEMINI_EVALUATOR_MODEL

genai.configure(api_key=GEMINI_API_KEY)

# Use GEMINI_EVALUATOR_MODEL from config
model = genai.GenerativeModel(GEMINI_EVALUATOR_MODEL)

def evaluate_answers(questions, answers, reference_context: list = None):
    scored_results = []
    # Convert list of context chunks to a single string for the prompt
    context_str = "\n".join(reference_context) if reference_context else "No additional reference context provided."

    for idx, q_obj in enumerate(questions):
        qid = f"q_{idx}"
        user_answer = answers.get(qid, "")
        question_text = q_obj.get("question", "")
        question_difficulty = q_obj.get("difficulty", "medium") # Default to medium if not specified

        # Combine prompt elements from both files, including reference_context and difficulty
        prompt = f"""
        Evaluate the following candidate answer for accuracy, reasoning quality, and depth.
        This question was rated as '{question_difficulty}' difficulty.

        Question: {question_text}
        Candidate Answer: {user_answer}
        Reference Context:
        {context_str}

        Score correctness 1-5.
        Score reasoning depth 1-5.
        Provide a detailed explanation that covers why the answer received its score, referencing the context where appropriate.
        Consider the question's difficulty when assigning scores.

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

        # Store the original question object along with the evaluation
        scored_results.append({
            "question": q_obj, # Store the full question object
            "answer": user_answer,
            "evaluation": result
        })

    return scored_results
