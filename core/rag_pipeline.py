# core/rag_pipeline.py
from agents.parser_agent import parse_resume_and_jd
from agents.retriever_agent import retrieve_domain_context
from agents.generator_agent import generate_questions


def run_pipeline(resume_text, jd_text):
    """Runs full pipeline: parse → retrieve → generate questions."""

    skills = parse_resume_and_jd(resume_text, jd_text)
    context_chunks = retrieve_domain_context(skills)
    questions = generate_questions(context_chunks)

    return {
        "skills": skills,
        "questions": questions
    }
