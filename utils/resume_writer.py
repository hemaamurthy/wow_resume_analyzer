# utils/resume_writer.py
from typing import List
import traceback

# Try to import transformers pipeline. If it fails (no internet or not installed),
# we gracefully fall back to a templated writer.
try:
    from transformers import pipeline
    MODEL_ID = "distilgpt2"   # smaller, faster to download
    try:
        resume_writer = pipeline("text-generation", model=MODEL_ID)
    except Exception:
        resume_writer = None
except Exception:
    resume_writer = None

def _template_resume(resume_text: str, job_title: str, job_skills: List[str], experience_level: str) -> str:
    """Safe fallback: construct a neat resume-like text using resume_text + job_skills."""
    lines = []
    header = f"{job_title} — Candidate (Auto-generated)\n"
    lines.append(header)
    lines.append("SUMMARY")
    summary = f"Experienced candidate targeting {job_title}. Focus areas: {', '.join(job_skills[:6])}.\n"
    lines.append(summary)
    lines.append("\nKEY SKILLS")
    lines.append(", ".join(job_skills or []))
    lines.append("\nPROJECT HIGHLIGHTS")
    # Build simple project suggestions using missing skills or listed skills
    for i, sk in enumerate(job_skills[:6], start=1):
        lines.append(f"- Project {i}: Used {sk} to solve a practical problem; describe measurable impact.")
    lines.append("\nEXPERIENCE / EDUCATION")
    lines.append("Add your roles here with bullets: Led X, Improved Y by Z%, Reduced time by ...")
    lines.append("\n---\nNotes: Edit the above to add real numbers and specific results. Use action verbs and keywords from the job description.")
    return "\n".join(lines)

def generate_resume(resume_text: str, job_title: str, job_skills: List[str], experience_level: str) -> str:
    """Try to generate with transformers pipeline; otherwise use fallback template."""
    skills_str = ", ".join(job_skills) if isinstance(job_skills, (list, tuple)) else str(job_skills)
    prompt = (
        f"Rewrite the resume for the role: {job_title}. Target skills: {skills_str}. "
        f"Experience level: {experience_level}. Make it ATS-friendly, bullet points, strong action verbs, quantify results when possible.\n\n"
        f"CURRENT RESUME:\n{resume_text}\n\nREWRITTEN RESUME:\n"
    )

    if resume_writer:
        try:
            out = resume_writer(prompt, max_length=600, do_sample=True, top_p=0.9, temperature=0.85, num_return_sequences=1)
            return out[0].get("generated_text", "").strip()
        except Exception:
            # if transformer fails, continue to fallback
            traceback.print_exc()

    # fallback
    return _template_resume(resume_text, job_title, job_skills, experience_level)
