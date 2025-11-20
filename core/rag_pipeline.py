# core/rag_pipeline.py
from agents.parser_agent import parse_resume_and_jd
from agents.retriever_agent import retrieve_domain_context
from agents.generator_agent import generate_initial_question_pool # Renamed import


def run_pipeline(resume_text, jd_text):
    """Runs full pipeline: parse → retrieve → generate questions."""

    parser_output = parse_resume_and_jd(resume_text, jd_text)
    common_skills = parser_output.get("common_skills", [])

    context_chunks = retrieve_domain_context(common_skills)
    question_pool = generate_initial_question_pool(context_chunks) # Renamed function call

    return {
        "parser_output": parser_output,
        "question_pool": question_pool, # Changed 'questions' to 'question_pool'
        "context_chunks": context_chunks,
    }
