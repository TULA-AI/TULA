# app/services/session_manager.py

from uuid import uuid4
from datetime import datetime, timedelta
from core.rag_pipeline import run_pipeline
from app.services.evaluator import evaluate_answers
from typing import Dict, Any


SESSIONS: Dict[str, Dict[str, Any]] = {}  # in-memory sessions

def create_session(candidate_name, candidate_email, job_id, job_description, duration_minutes=30):
    session_id = str(uuid4())
    invite_token = str(uuid4())[:8]  # short token

    # initial placeholders, real values will be set after resume upload and pipeline run
    SESSIONS[session_id] = {
        "invite_token": invite_token,
        "candidate_name": candidate_name,
        "candidate_email": candidate_email,
        "job_id": job_id,
        "job_description": job_description,
        "created_at": datetime.utcnow().isoformat(),
        "expires_at": (datetime.utcnow() + timedelta(minutes=duration_minutes)).isoformat(),
        "resume_text": None,
        "resume_filename": None,
        "resume_parsed": False,
        "skills": [],       # extracted skills from JD/resume
        "questions": [],    # generated questions
        "answers": {},      # question_id -> answer
        "current_index": 0,
        "completed": False,
        "score_report": None,
    }

    return session_id, invite_token


def attach_resume_to_session(session_id: str, filename: str, file_bytes: bytes, name: str, email: str):
    """
    Save resume bytes in session, parse text, run pipeline to extract skills/questions.
    """
    session = SESSIONS.get(session_id)
    if not session:
        return None

    # store metadata
    session["candidate_name"] = name or session.get("candidate_name")
    session["candidate_email"] = email or session.get("candidate_email")
    session["resume_filename"] = filename

    # Try to extract text from PDF bytes (best-effort). Use PyPDF2 if available.
    try:
        from io import BytesIO
        from PyPDF2 import PdfReader
        reader = PdfReader(BytesIO(file_bytes))
        pages = [p.extract_text() or "" for p in reader.pages]
        resume_text = "\n".join(pages)
        resume_text = resume_text.strip()
    except Exception:
        # fallback: raw bytes -> little useful, but leave placeholder
        resume_text = " ".join(filename.split())  # minimal placeholder

    session["resume_text"] = resume_text
    session["resume_parsed"] = True

    # Run a simple pipeline to extract skills and generate questions based on JD & resume
    rag_output = run_pipeline(resume_text, session.get("job_description", ""))
    session["skills"] = rag_output.get("skills", [])
    session["questions"] = rag_output.get("questions", [])
    session["current_index"] = 0
    return session


def get_next_question(session_id: str):
    session = SESSIONS.get(session_id)
    if not session:
        return None

    idx = session.get("current_index", 0)
    ques_list = session.get("questions", [])

    if idx >= len(ques_list):
        return None

    q_text = ques_list[idx]
    question = {
        "question_id": f"q_{idx}",
        "text": q_text
    }

    session["current_index"] = idx + 1
    return question


def submit_answer(session_id: str, question_id: str, answer: str):
    session = SESSIONS.get(session_id)
    if not session:
        return None
    session["answers"][question_id] = {
        "answer": answer,
        "answered_at": datetime.utcnow().isoformat()
    }
    return True


def complete_test(session_id: str):
    session = SESSIONS.get(session_id)
    if not session:
        return None

    if session.get("completed"):
        # if already completed, return stored report
        return build_report(session_id)

    # Evaluate answers using evaluator
    evaluation_report = evaluate_answers(
        session.get("questions", []),
        session.get("answers", {})
    )

    session["score_report"] = evaluation_report
    session["completed"] = True
    session["completed_at"] = datetime.utcnow().isoformat()

    return build_report(session_id)


def build_report(session_id: str):
    session = SESSIONS.get(session_id)
    if not session:
        return None

    return {
        "session_id": session_id,
        "candidate_email": session.get("candidate_email"),
        "candidate_name": session.get("candidate_name"),
        "job_id": session.get("job_id"),
        "skills_tested": session.get("skills"),
        "score_report": session.get("score_report"),
        "resume_filename": session.get("resume_filename"),
        "resume_parsed": session.get("resume_parsed"),
        "job_description": session.get("job_description"),
        "completed_at": session.get("completed_at"),
    }


def get_all_reports():
    reports = []
    for sid, sess in SESSIONS.items():
        # include only sessions that have answers or are completed
        if sess.get("answers") or sess.get("completed"):
            reports.append(build_report(sid))
    return reports
