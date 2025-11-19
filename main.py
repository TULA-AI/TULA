# main.py
from core.rag_pipeline import run_pipeline
from agents.parser_agent import extract_text_from_pdf


if __name__ == "__main__":
    resume_path = "data/sample_docs/Sanskar_Srivastava_resume.pdf"
    jd_path = "data/sample_docs/sample_jd.txt"

    # --- Load Resume ---
    if resume_path.endswith(".pdf"):
        resume_text = extract_text_from_pdf(resume_path)
    else:
        resume_text = open(resume_path).read()

    # --- Load Job Description ---
    jd_text = open(jd_path).read()

    # --- Run full pipeline ---
    result = run_pipeline(resume_text, jd_text)

    # --- Output ---
    print("\n=== Extracted Skills ===")
    print(result["skills"])

    print("\n=== Generated Questions ===")
    for i, q in enumerate(result["questions"], 1):
        print(f"{i}. {q}")
