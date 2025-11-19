# agents/generator_agent.py
import json
import re
import google.generativeai as genai
from core.config import GEMINI_API_KEY, GEMINI_GENERATOR_MODEL

genai.configure(api_key=GEMINI_API_KEY)


def generate_questions(context_chunks, role="Data Scientist"):
    context_text = "\n".join(context_chunks)
    
    # We want a pool of questions for adaptive testing
    num_questions_per_difficulty = 3 

    prompt = (
        "You are an expert technical interviewer. Given the following context, generate "
        f"exactly {num_questions_per_difficulty} open-ended interview questions for each difficulty level "
        "('easy', 'medium', 'hard') for a candidate applying for a {role} position. "
        "The questions should test deep understanding of the topics in the context.\n\n"
        f"Context:\n{context_text}\n\n"
        "Return ONLY a JSON object. The keys of the object should be 'easy', 'medium', and 'hard'. "
        "Each key's value should be an array of question objects. "
        "Each question object in the array should have two keys: "
        "'question' (string) for the interview question and 'difficulty' (string) for its difficulty level."
        "Example: {'easy': [{{'question': 'What is X?', 'difficulty': 'easy'}}], 'medium': [...], 'hard': [...]}"
    )

    model = genai.GenerativeModel(GEMINI_GENERATOR_MODEL)
    response = model.generate_content(prompt)
    text = response.text.strip()
    
    try:
        cleaned_text = text.replace("```json", "").replace("```", "")
        question_pool = json.loads(cleaned_text)
        
        # Basic validation for the expected structure
        if not isinstance(question_pool, dict) or \
           not all(diff in question_pool for diff in ['easy', 'medium', 'hard']):
            raise ValueError("Unexpected JSON structure from Gemini: Missing difficulty keys.")
        
        for diff in ['easy', 'medium', 'hard']:
            if not isinstance(question_pool[diff], list) or \
               not all(isinstance(q, dict) and "question" in q and "difficulty" in q for q in question_pool[diff]):
                raise ValueError(f"Unexpected JSON structure for '{diff}' questions.")
                
        return question_pool
    except (json.JSONDecodeError, AttributeError, ValueError) as e:
        print(f"Error parsing JSON from generator agent: {e}")
        # Fallback to a single generic question if parsing fails
        return {
            "easy": [{"question": "What is your main skill?", "difficulty": "easy"}],
            "medium": [{"question": "Describe a project you worked on.", "difficulty": "medium"}],
            "hard": [{"question": "Solve a complex problem.", "difficulty": "hard"}]
        }
    
