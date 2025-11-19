from fastapi import APIRouter, UploadFile, File, Form
from core.rag_pipeline import run_pipeline
from app.utils.pdf_utils import extract_text_from_pdf

router = APIRouter()

@router.post("/run")
async def run_rag_pipeline(
    resume: UploadFile = File(...),
    jd: UploadFile = File(...)
):
    # --- Read resume ---
    if resume.filename.endswith(".pdf"):
        resume_text = extract_text_from_pdf(await resume.read())
    else:
        resume_text = (await resume.read()).decode()

    # --- Read JD ---
    if jd.filename.endswith(".pdf"):
        jd_text = extract_text_from_pdf(await jd.read())
    else:
        jd_text = (await jd.read()).decode()

    # --- Run RAG pipeline ---
    result = run_pipeline(resume_text, jd_text)

    return {
        "status": "success",
        "skills_extracted": result["skills"],
        "questions_generated": result["questions"],
    }
