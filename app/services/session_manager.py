# app/services/session_manager.py

import json
from uuid import uuid4
from datetime import datetime, timedelta
from core.rag_pipeline import run_pipeline
from app.services.evaluator import evaluate_answers
from app.services.quick_check_service import quick_check_answer # Import quick_check
from agents.generator_agent import generate_adaptive_question_batch # Import for background generation
from typing import Dict, Any

# ... (rest of the file is the same until _determine_next_difficulty)

# Helper for background question generation
def _generate_next_question_batch_background(session_id: str, context_chunks: list, role: str, target_difficulty: str):
    session = SESSIONS.get(session_id)
    if not session:
        return
    
    print(f"[Background] Generating next batch for difficulty: {target_difficulty}")
    new_questions = generate_adaptive_question_batch(context_chunks, role, target_difficulty, count=3) # Generate 3 questions
    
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

    # Determine next difficulty based on the last performance signal
    current_difficulty = "medium" # Start with medium by default
    if session["performance_signals"]:
        last_signal = session["performance_signals"][-1]
        last_difficulty = session["difficulty_path"][-1] if session["difficulty_path"] else "medium" # Default if no path yet
        current_difficulty = _determine_next_difficulty(last_signal, last_difficulty)

    # Try to get a question from the determined difficulty
    question_to_serve = None
    difficulties_to_try = [current_difficulty]
    if current_difficulty == "medium":
        difficulties_to_try = ["medium", "easy", "hard"] # Try easier or harder if medium exhausted
    elif current_difficulty == "easy":
        difficulties_to_try = ["easy", "medium", "hard"]
    elif current_difficulty == "hard":
        difficulties_to_try = ["hard", "medium", "easy"]

    for diff in difficulties_to_try:
        if diff in session["question_pool"]:
            q_list_for_diff = session["question_pool"][diff]
            idx_for_diff = session["current_question_index_by_difficulty"][diff]
            
            # Find a question that hasn't been asked yet
            for i in range(idx_for_diff, len(q_list_for_diff)):
                q_candidate = q_list_for_diff[i]
                is_asked = False
                for asked_q_item in session["asked_questions"]:
                    if asked_q_item["question"]["question"] == q_candidate["question"]:
                        is_asked = True
                        break
                
                if not is_asked:
                    question_to_serve = q_candidate
                    session["current_question_index_by_difficulty"][diff] = i + 1 # Update index for next time
                    break
            if question_to_serve:
                break
    
    if not question_to_serve:
        # If no question found after trying all difficulties, end test (or generate on-the-fly if necessary)
        # For now, we end the test
        return None

    session["current_index"] += 1 # Total questions asked increment
    question_id = f"q_{session['current_index']}"
    
    session["asked_questions"].append({
        "question_id": question_id,
        "question": question_to_serve,
    })
    session["difficulty_path"].append(question_to_serve["difficulty"])
    session["current_question_id"] = question_id

    # Enqueue background task to generate next batch of questions
    # based on the current context and target difficulty
    background_tasks.add_task(
        _generate_next_question_batch_background,
        session_id=session_id,
        context_chunks=session["context_chunks"],
        role=session["job_description"], # Using job_description as role for now
        target_difficulty=current_difficulty # Generate more questions of the current suggested difficulty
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
        return False # Cannot submit answer if session is completed or expired

    session["answers"][question_id] = {
        "answer": answer,
        "answered_at": datetime.utcnow().isoformat()
    }
    
    # Perform a quick check on the answer to get a signal for the next question
    last_asked_q = session["asked_questions"][-1]["question"]
    question_text = last_asked_q.get("question")
    
    signal = quick_check_answer(question_text, answer)
    session["performance_signals"].append(signal)
    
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
