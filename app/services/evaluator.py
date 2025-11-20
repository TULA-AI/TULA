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

    print(f"DEBUG: evaluate_answers called with {len(questions)} questions and {len(answers)} answers.")

    for item in questions: # `questions` is now the list of asked_question objects
        qid = item.get("question_id")
        q_obj = item.get("question", {})
        
        user_answer_obj = answers.get(qid, {})
        user_answer = user_answer_obj.get("answer", "") # Get the actual answer string
        
        question_text = q_obj.get("question", "")
        question_difficulty = q_obj.get("difficulty", "medium")

        print(f"DEBUG: Evaluating QID: {qid}, Question: {question_text[:50]}...")
        print(f"DEBUG: User Answer: {user_answer[:50]}...")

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
            print(f"DEBUG: Gemini raw response: {result[:100]}...")
        except Exception as e:
            result = {"error": str(e)}
            print(f"DEBUG: Exception during Gemini call: {e}")

        # Store the original question object along with the evaluation
        scored_results.append({
            "question": q_obj, # Store the full question object
            "answer": user_answer,
            "evaluation": result
        })
    
    print(f"DEBUG: evaluate_answers returning {len(scored_results)} scored results.")
    return scored_results
