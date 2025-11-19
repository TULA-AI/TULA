# app/services/session_manager.py

import json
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
        "question_pool": {},    # Generated questions, structured by difficulty
        "asked_questions": [],  # Questions actually presented to the candidate
        "current_question_index_by_difficulty": {"easy": 0, "medium": 0, "hard": 0}, # Track next question index for each difficulty
        "current_question_id": None, # The ID of the question currently being answered
        "difficulty_path": [], # Log the difficulty sequence
        "answers": {},      # question_id -> answer
        "current_index": 0, # Total questions asked
        "completed": False,
        "score_report": None,
        "context_chunks": [],
        "parser_output": None, 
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
    
    # Store the entire parser output and also extract skills for backward compatibility
    parser_output = rag_output.get("parser_output", {})
    session["parser_output"] = parser_output
    session["skills"] = parser_output.get("common_skills", [])
    
    session["question_pool"] = rag_output.get("question_pool", {}) # Store the question pool
    session["context_chunks"] = rag_output.get("context_chunks", [])
    
    # Initialize indexes for adaptive question selection
    session["current_question_index_by_difficulty"] = {"easy": 0, "medium": 0, "hard": 0}
    session["asked_questions"] = [] # Clear previously asked questions
    session["difficulty_path"] = [] # Clear previous difficulty path
    session["current_index"] = 0 # Reset total questions asked
    session["current_question_id"] = None # Reset current question ID
    return session


def _check_session_expired(session: Dict[str, Any]) -> bool:
    """Checks if the session has expired."""
    expires_at_str = session.get("expires_at")
    if not expires_at_str:
        return False # No expiration set

    expires_at = datetime.fromisoformat(expires_at_str)
    if datetime.utcnow() >= expires_at:
        session["completed"] = True
        session["completed_at"] = datetime.utcnow().isoformat()
        return True
    return False

def _determine_next_difficulty(last_evaluation: Dict[str, Any], current_difficulty: str) -> str:
    if not last_evaluation:
        return current_difficulty # Stick to current if no evaluation

    try:
        eval_obj = json.loads(last_evaluation.get("evaluation", "{}").replace("```json", "").replace("```", ""))
        correctness = eval_obj.get("correctness")

        if correctness is None: # Cannot determine, stick to current
            return current_difficulty

        difficulty_levels = ["easy", "medium", "hard"]
        current_idx = difficulty_levels.index(current_difficulty)

        if correctness >= 4: # Good answer, try harder
            return difficulty_levels[min(current_idx + 1, len(difficulty_levels) - 1)]
        elif correctness <= 2: # Bad answer, try easier
            return difficulty_levels[max(current_idx - 1, 0)]
        else: # Medium answer, stay at same difficulty
            return current_difficulty
    except (json.JSONDecodeError, ValueError):
        return current_difficulty # Fallback


def get_next_question(session_id: str):
    session = SESSIONS.get(session_id)
    if not session:
        return None

    if session.get("completed") or _check_session_expired(session):
        return None

    # Determine next difficulty based on previous answer's evaluation
    current_difficulty = "medium" # Start with medium by default
    if session["asked_questions"]:
        last_asked_q_id = session["asked_questions"][-1]["question_id"]
        last_answer = session["answers"].get(last_asked_q_id)
        if last_answer and session["score_report"]:
            # Find the evaluation for the last asked question
            last_eval = next((sr for sr in session["score_report"] if sr["question"]["question"] == session["asked_questions"][-1]["question"]["question"]), None)
            if last_eval:
                current_difficulty = _determine_next_difficulty(last_eval, session["asked_questions"][-1]["question"]["difficulty"])

    # Try to get a question from the determined difficulty
    question_to_serve = None
    difficulties_to_try = [current_difficulty]
    if current_difficulty == "medium":
        difficulties_to_try = ["medium", "easy", "hard"] # Try easier or harder if medium exhausted
    elif current_difficulty == "easy":
        difficulties_to_try = ["easy", "medium"] # Can't go easier
    elif current_difficulty == "hard":
        difficulties_to_try = ["hard", "medium"] # Can't go harder

    for diff in difficulties_to_try:
        if diff in session["question_pool"]:
            q_list_for_diff = session["question_pool"][diff]
            idx_for_diff = session["current_question_index_by_difficulty"][diff]
            
            if idx_for_diff < len(q_list_for_diff):
                # Check if question has already been asked
                is_asked = False
                for asked_q in session["asked_questions"]:
                    if asked_q["question"]["question"] == q_list_for_diff[idx_for_diff]["question"]:
                        is_asked = True
                        break
                
                if not is_asked:
                    question_to_serve = q_list_for_diff[idx_for_diff]
                    session["current_question_index_by_difficulty"][diff] += 1
                    break
                else: # Question already asked, try next in this difficulty
                    session["current_question_index_by_difficulty"][diff] += 1
                    # Recurse to find another question, or fall through to next difficulty
                    return get_next_question(session_id) # Recursive call to find next question

    if not question_to_serve:
        # If no question found after trying all difficulties, end test
        return None

    session["current_index"] += 1 # Total questions asked increment
    question_id = f"q_{session['current_index']}"
    
    session["asked_questions"].append({
        "question_id": question_id,
        "question": question_to_serve,
    })
    session["difficulty_path"].append(question_to_serve["difficulty"])
    session["current_question_id"] = question_id

    return {
        "question_id": question_id,
        "text": question_to_serve["question"],
        "difficulty": question_to_serve["difficulty"]
    }


def submit_answer(session_id: str, question_id: str, answer: str):
    session = SESSIONS.get(session_id)
    if not session:
        return None

    if session.get("completed") or _check_session_expired(session):
        return False # Cannot submit answer if session is completed or expired

    session["answers"][question_id] = {
        "answer": answer,
        "answered_at": datetime.utcnow().isoformat()
    }
    
    # Re-evaluate the session immediately after an answer is submitted
    # This ensures adaptive logic has the latest evaluation
    current_questions_for_eval = [item["question"] for item in session["asked_questions"]] # Pass the question objects
    evaluation_report = evaluate_answers(
        current_questions_for_eval, # Pass the list of question objects
        session.get("answers", {}),
        session.get("context_chunks", [])
    )
    session["score_report"] = evaluation_report
    
    return True


def complete_test(session_id: str):
    session = SESSIONS.get(session_id)
    if not session:
        return None

    if session.get("completed"):
        # if already completed, return stored report
        return build_report(session_id)
        
    # Ensure score_report reflects all asked questions and answers
    # This was previously done in submit_answer, but ensure it's finalized here
    current_questions_for_eval = [item["question"] for item in session["asked_questions"]]
    evaluation_report = evaluate_answers(
        current_questions_for_eval,
        session.get("answers", {}),
        session.get("context_chunks", [])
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
        "parser_output": session.get("parser_output"),
        "questions_asked": [q["question"] for q in session.get("asked_questions", [])], # Use asked_questions
        "difficulty_path": session.get("difficulty_path", []), # Add difficulty path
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
