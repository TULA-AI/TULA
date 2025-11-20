# app/routers/test_session.py
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from pydantic import BaseModel
from uuid import uuid4
from typing import Optional
from fastapi import BackgroundTasks # Import BackgroundTasks
from app.services.session_manager import (
    create_session,
    get_next_question,
    submit_answer,
    complete_test,
    SESSIONS,
    attach_resume_to_session,
    get_all_reports,
)
from app.services.minio_client import upload_file_to_minio # Import Minio client
from app.services.email_service import send_invite_email # Import email service
from app.routers.auth_router import get_current_user # Import auth dependency

router = APIRouter(prefix="/test", tags=["Test Session"])


# ------------------- Request Models -------------------

class CreateSessionRequest(BaseModel):
    candidate_name: str
    candidate_email: str
    job_id: str
    job_description: str
    duration_minutes: int = 30


class SubmitAnswerRequest(BaseModel):
    question_id: str
    answer: str


# ------------------- HR Creates Invite -------------------

@router.post("/create")
def create_test_session(payload: CreateSessionRequest, token: str = Depends(get_current_user)):
    session_id, token = create_session(
        payload.candidate_name,
        payload.candidate_email,
        payload.job_id,
        payload.job_description,
        payload.duration_minutes,
    )
    test_link = f"http://localhost:3001/test?token={token}"
    
    # Send invitation email
    email_sent = send_invite_email(
        to_email=payload.candidate_email,
        token=token,
        test_link=test_link,
        candidate_name=payload.candidate_name,
    )
    
    return {
        "session_id": session_id,
        "token": token,  # frontend expects `token`
        "test_link": test_link,
        "email_sent": email_sent
    }


# ------------------- Candidate Starts Test -------------------

@router.get("/start")
def start_test(token: str):
    for session_id, session in SESSIONS.items():
        if session.get("invite_token") == token:
            return {"session_id": session_id, "expires_at": session.get("expires_at")}

    raise HTTPException(status_code=404, detail="Invalid token")


# ------------------- Candidate Upload Resume -------------------

@router.post("/{session_id}/upload-resume")
async def upload_resume(
    session_id: str,
    resume: UploadFile = File(...),
    name: str = Form(...),
    email: str = Form(...)
):
    if session_id not in SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")

    # Save file to temp location and attach to session (parsing happens in session manager)
    content = await resume.read()
    filename = resume.filename
    attach_resume_to_session(session_id, filename, content, name, email)

    return {"status": "uploaded"}


# ------------------- Question Flow -------------------

@router.get("/{session_id}/next")
def fetch_next(session_id: str, background_tasks: BackgroundTasks):
    question = get_next_question(session_id, background_tasks)
    if not question:
        raise HTTPException(status_code=404, detail="No more questions")
    return question


@router.post("/{session_id}/answer")
def submit_test_answer(session_id: str, payload: SubmitAnswerRequest):
    res = submit_answer(session_id, payload.question_id, payload.answer)
    if res is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"status": "recorded"}


@router.post("/{session_id}/complete")
def complete_test_session(session_id: str):
    report = complete_test(session_id)
    if not report:
        raise HTTPException(status_code=404, detail="Session not found")
    return report


# ------------------- HR: List Results -------------------

@router.get("/results")
def all_results(token: str = Depends(get_current_user)):
    """
    Return a list of session reports for sessions that have at least one answer or are completed.
    """
    return get_all_reports()

@router.post("/{session_id}/proctoring-upload")
async def proctoring_upload(
    session_id: str,
    snapshot: UploadFile = File(...)
):
    if session_id not in SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")

    content = await snapshot.read()
    filename = f"proctoring/{session_id}/{snapshot.filename}"
    
    success = upload_file_to_minio(content, filename, content_type=snapshot.content_type)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to upload snapshot to Minio")

    return {"status": "uploaded", "filename": filename}
