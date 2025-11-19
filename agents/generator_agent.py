# agents/generator_agent.py
import google.generativeai as genai
from core.config import GEMINI_API_KEY

import os
from dotenv import load_dotenv
load_dotenv()

genai.configure(api_key=GEMINI_API_KEY)
from langchain_google_genai import ChatGoogleGenerativeAI



def generate_questions(context_chunks, role="Data Scientist"):
    context_text = "\n".join(context_chunks)
    prompt = (
        "Given the following context extracted from resumes and job descriptions, "
        "generate 5 adaptive, open-ended interview questions that test understanding "
        "of the candidate's domain knowledge.\n\n"
        f"Context:\n{context_chunks}\n\n"
        "Return the questions as a numbered list."
    )

    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(prompt)
    text = response.text.strip()
    questions = [q.strip() for q in text.split("\n") if q.strip()]
    return questions
    
