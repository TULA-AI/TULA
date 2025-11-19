# agents/parser_agent.py
import google.generativeai as genai
from core.config import GEMINI_API_KEY
from PyPDF2 import PdfReader

import os
from dotenv import load_dotenv
load_dotenv()

genai.configure(api_key=GEMINI_API_KEY)


def parse_resume_and_jd(resume_text, jd_text):
    """Extract overlapping technical skills from resume + JD."""
    prompt = f"""
    Extract the key technical skills and domain topics shared between this Resume and Job Description.
    Provide the output as a comma-separated list only.

    Resume:
    {resume_text}

    Job Description:
    {jd_text}
    """

    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(prompt)

    text = response.text or ""
    return [s.strip() for s in text.split(",") if s.strip()]


def extract_text_from_pdf(pdf_path):
    """Extract text from a PDF."""
    text = ""
    with open(pdf_path, "rb") as f:
        reader = PdfReader(f)
        for page in reader.pages:
            text += page.extract_text() or ""
    return text
