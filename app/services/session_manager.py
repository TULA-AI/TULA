# app/services/session_manager.py
import json
from uuid import uuid4
from datetime import datetime, timedelta
from core.rag_pipeline import run_pipeline
from app.services.evaluator import evaluate_answers
from app.services.quick_check_service import quick_check_answer
from agents.generator_agent import generate_adaptive_question_batch
from core.config import MAX_QUESTIONS # Import MAX_QUESTIONS
from typing import Dict, Any

SESSIONS: Dict[str, Dict[str, Any]] = {}

def create_session(candidate_name, candidate_email, job_id, job_description, duration_minutes=30):
    session_id = str(uuid4())
    invite_token = str(uuid4())[:8]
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
        "skills": [],
        "question_pool": {},
        "asked_questions": [],
        "current_question_index_by_difficulty": {"easy": 0, "medium": 0, "hard": 0},
        "current_question_id": None,
        "difficulty_path": [],
        "performance_signals": [],
        "answers": {},
        "current_index": 0,
        "completed": False,
        "score_report": None,
        "context_chunks": [],
        "parser_output": None, 
    }
    return session_id, invite_token

def attach_resume_to_session(session_id: str, filename: str, file_bytes: bytes, name: str, email: str):
    session = SESSIONS.get(session_id)
    if not session:
        return None
    session["candidate_name"] = name or session.get("candidate_name")
    session["candidate_email"] = email or session.get("candidate_email")
    session["resume_filename"] = filename
    try:
        from io import BytesIO
        from PyPDF2 import PdfReader
        reader = PdfReader(BytesIO(file_bytes))
        pages = [p.extract_text() or "" for p in reader.pages]
        resume_text = "\n".join(pages)
        resume_text = resume_text.strip()
    except Exception:
        resume_text = " ".join(filename.split())
    session["resume_text"] = resume_text
    session["resume_parsed"] = True
    rag_output = run_pipeline(resume_text, session.get("job_description", ""))
    parser_output = rag_output.get("parser_output", {})
    session["parser_output"] = parser_output
    session["skills"] = parser_output.get("common_skills", [])
    session["question_pool"] = rag_output.get("question_pool", {})
    session["context_chunks"] = rag_output.get("context_chunks", [])
    session["current_question_index_by_difficulty"] = {"easy": 0, "medium": 0, "hard": 0}
    session["asked_questions"] = []
    session["difficulty_path"] = []
    session["current_index"] = 0
    session["current_question_id"] = None
    return session

def _check_session_expired(session: Dict[str, Any]) -> bool:
    expires_at_str = session.get("expires_at")
    if not expires_at_str:
        return False
    expires_at = datetime.fromisoformat(expires_at_str)
    if datetime.utcnow() >= expires_at:
        session["completed"] = True
        session["completed_at"] = datetime.utcnow().isoformat()
        return True
    return False

def _determine_next_difficulty(last_signal: str, current_difficulty: str) -> str:
    difficulty_levels = ["easy", "medium", "hard"]
    current_idx = difficulty_levels.index(current_difficulty)
    if last_signal == 'good':
        return difficulty_levels[min(current_idx + 1, len(difficulty_levels) - 1)]
    elif last_signal == 'bad':
        return difficulty_levels[max(current_idx - 1, 0)]
    else:
        return current_difficulty

def _generate_next_question_batch_background(session_id: str, context_chunks: list, role: str, target_difficulty: str):
    session = SESSIONS.get(session_id)
    if not session:
        return
    print(f"[Background] Generating next batch for difficulty: {target_difficulty}")
    new_questions = generate_adaptive_question_batch(context_chunks, role, target_difficulty, count=3)
    if new_questions:
        if target_difficulty not in session["question_pool"]:
            session["question_pool"][target_difficulty] = []
        session["question_pool"][target_difficulty].extend(new_questions)
        print(f"[Background] Added {len(new_questions)} new {target_difficulty} questions to session {session_id}")

def get_next_question(session_id: str, background_tasks):
    session = SESSIONS.get(session_id)
    if not session:
        return None
    if session.get("completed") or _check_session_expired(session):
        return None

    # Check if the maximum number of questions has been reached
    if session["current_index"] >= MAX_QUESTIONS:
        return None # Return None to signal no more questions
    current_difficulty = "medium"
    if session["performance_signals"]:
        last_signal = session["performance_signals"][-1]
        last_difficulty = session["difficulty_path"][-1] if session["difficulty_path"] else "medium"
        current_difficulty = _determine_next_difficulty(last_signal, last_difficulty)
    question_to_serve = None
    difficulties_to_try = [current_difficulty]
    if current_difficulty == "medium":
        difficulties_to_try = ["medium", "easy", "hard"]
    elif current_difficulty == "easy":
        difficulties_to_try = ["easy", "medium", "hard"]
    elif current_difficulty == "hard":
        difficulties_to_try = ["hard", "medium", "easy"]
    for diff in difficulties_to_try:
        if diff in session["question_pool"]:
            q_list_for_diff = session["question_pool"][diff]
            idx_for_diff = session["current_question_index_by_difficulty"][diff]
            for i in range(idx_for_diff, len(q_list_for_diff)):
                q_candidate = q_list_for_diff[i]
                is_asked = False
                for asked_q_item in session["asked_questions"]:
                    if asked_q_item["question"]["question"] == q_candidate["question"]:
                        is_asked = True
                        break
                if not is_asked:
                    question_to_serve = q_candidate
                    session["current_question_index_by_difficulty"][diff] = i + 1
                    break
            if question_to_serve:
                break
    if not question_to_serve:
        return None
    session["current_index"] += 1
    question_id = f"q_{session['current_index']}"
    session["asked_questions"].append({
        "question_id": question_id,
        "question": question_to_serve,
    })
    session["difficulty_path"].append(question_to_serve["difficulty"])
    session["current_question_id"] = question_id
    background_tasks.add_task(
        _generate_next_question_batch_background,
        session_id=session_id,
        context_chunks=session["context_chunks"],
        role=session["job_description"],
        target_difficulty=current_difficulty
    )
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
        return False
    session["answers"][question_id] = {
        "answer": answer,
        "answered_at": datetime.utcnow().isoformat()
    }
    last_asked_q = next((q for q in session["asked_questions"] if q["question_id"] == question_id), None)
    if last_asked_q:
        question_text = last_asked_q["question"].get("question")
        signal = quick_check_answer(question_text, answer)
        session["performance_signals"].append(signal)
    return True

def complete_test(session_id: str):
    session = SESSIONS.get(session_id)
    if not session:
        return None
    if session.get("completed"):
        return build_report(session_id)
    evaluation_report = evaluate_answers(
        session["asked_questions"],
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

    # Calculate overall score
    overall_score = 0.0
    total_score = 0
    num_scored_questions = 0
    
    score_report = session.get("score_report", [])
    if score_report:
        for report_item in score_report:
            try:
                eval_str = report_item.get("evaluation", "{}")
                eval_obj = json.loads(eval_str.replace("```json", "").replace("```", ""))
                correctness = eval_obj.get("correctness", 0)
                reasoning = eval_obj.get("reasoning", 0)
                
                # Each question is out of 10 (5+5), so we add them up
                total_score += correctness + reasoning
                num_scored_questions += 1
            except (json.JSONDecodeError, AttributeError):
                continue # Skip items with malformed evaluation

    if num_scored_questions > 0:
        # Average score out of 10, then scale to 5
        average_score_out_of_10 = total_score / num_scored_questions
        overall_score = (average_score_out_of_10 / 10) * 5

    return {
        "session_id": session_id,
        "candidate_email": session.get("candidate_email"),
        "candidate_name": session.get("candidate_name"),
        "job_id": session.get("job_id"),
        "skills_tested": session.get("skills"),
        "parser_output": session.get("parser_output"),
        "questions_asked": [q["question"] for q in session.get("asked_questions", [])],
        "difficulty_path": session.get("difficulty_path", []),
        "score_report": session.get("score_report"),
        "overall_score": round(overall_score, 2), # Add overall score, rounded to 2 decimal places
        "resume_filename": session.get("resume_filename"),
        "resume_parsed": session.get("resume_parsed"),
        "job_description": session.get("job_description"),
        "completed_at": session.get("completed_at"),
    }

def get_all_reports():
    reports = []
    for sid, sess in SESSIONS.items():
        if sess.get("answers") or sess.get("completed"):
            reports.append(build_report(sid))
    return reports