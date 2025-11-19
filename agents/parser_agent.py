# agents/parser_agent.py
import json
import google.generativeai as genai
from core.config import GEMINI_API_KEY, GEMINI_PARSER_MODEL
from PyPDF2 import PdfReader

genai.configure(api_key=GEMINI_API_KEY)


def parse_resume_and_jd(resume_text, jd_text):
    """
    Performs a pre-screening analysis of a resume against a job description.
    Extracts basic requirement matching, an analysis, and shared technical skills.
    """
    prompt = f"""
    You are an expert HR Technology Analyst. Analyze the provided Resume and Job Description.
    Perform two tasks:
    1.  Determine if the candidate meets the basic, non-negotiable requirements from the Job Description (e.g., years of experience, specific degree, certifications).
    2.  Extract the key technical skills and domain topics that are shared between the resume and the job description.

    Return your analysis as a single JSON object with the following keys:
    - "basic_requirements_met": boolean (true if the candidate seems to meet the core requirements, false otherwise)
    - "requirements_analysis": string (a brief 1-2 sentence explanation for your decision on requirements)
    - "common_skills": array of strings (the list of shared technical skills)

    Resume:
    {resume_text}

    Job Description:
    {jd_text}

    Provide ONLY the JSON object in your response.
    """

    model = genai.GenerativeModel(GEMINI_PARSER_MODEL)
    response = model.generate_content(prompt)

    try:
        # Clean the response to ensure it's a valid JSON string
        text = response.text.strip().replace("```json", "").replace("```", "")
        parsed_json = json.loads(text)
        return parsed_json
    except (json.JSONDecodeError, AttributeError) as e:
        print(f"Error parsing JSON from parser agent: {e}")
        # Return a default error structure
        return {
            "basic_requirements_met": False,
            "requirements_analysis": "Error: Could not parse the analysis from the AI model.",
            "common_skills": []
        }


def extract_text_from_pdf(pdf_path):
    """Extract text from a PDF."""
    text = ""
    with open(pdf_path, "rb") as f:
        reader = PdfReader(f)
        for page in reader.pages:
            text += page.extract_text() or ""
    return text
