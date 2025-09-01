# utils/ai_scoring.py
import re
from typing import Dict, List, Tuple

def score_resume(resume_text: str, job_title: str, job_desc: str, skills: List[str], exp_level: str) -> Tuple[int, Dict]:
    """
    Lightweight heuristic scoring.
    Returns (score, analysis_dict).
    """
    text = (resume_text or "").lower()
    jd = (job_desc or "").lower()

    # word length heuristic
    length = len(text.split())
    score = 0
    if 250 <= length <= 900:
        score += 25
    elif 150 <= length < 250 or 900 < length <= 1200:
        score += 15
    else:
        score += 5

    # keywords match
    found = 0
    missing = []
    for sk in skills:
        sk_l = sk.strip().lower()
        if not sk_l:
            continue
        if re.search(rf"\b{re.escape(sk_l)}\b", text):
            found += 1
        else:
            missing.append(sk.strip())
    if skills:
        score += min(45, int((found / max(1, len(skills))) * 45))

    # date presence
    has_dates = bool(re.search(r"(20\d{2}|19\d{2})", text))
    score += 10 if has_dates else 2

    # action verbs
    verbs = ["led","built","developed","improved","automated","designed","optimized","created","delivered","implemented"]
    has_verbs = any(v in text for v in verbs)
    score += 10 if has_verbs else 3

    # contact info
    has_contact = ("@" in text) or bool(re.search(r"\+?\d[\d\-\s]{7,}", text))
    score += 10 if has_contact else 3

    score = max(0, min(100, score))

    analysis = {
        "length_words": length,
        "found_skills": found,
        "missing_keywords": missing,
        "has_dates": has_dates,
        "has_verbs": has_verbs,
        "has_contact": has_contact,
        "exp_level": exp_level,
        "job_title": job_title,
    }
    return score, analysis

def build_top_fixes(analysis: Dict) -> List[str]:
    fixes = []
    if analysis.get("missing_keywords"):
        fixes.append("Add missing JD skills (keywords)")
    if not analysis.get("has_dates"):
        fixes.append("Add clear experience/education dates")
    if not analysis.get("has_verbs"):
        fixes.append("Start bullets with strong action verbs")
    if not analysis.get("has_contact"):
        fixes.append("Add email/phone in header")
    if analysis.get("length_words", 0) < 250:
        fixes.append("Increase depth: quantify impact")
    if analysis.get("length_words", 0) > 900:
        fixes.append("Trim to focused achievements")
    return fixes[:8] or ["Minor polish needed"]

def build_good_things(analysis: Dict) -> List[str]:
    good = []
    if analysis.get("has_verbs"):
        good.append("Strong action verbs")
    if analysis.get("has_dates"):
        good.append("Dates present")
    if analysis.get("length_words", 0) <= 900:
        good.append("Reasonable length")
    if not analysis.get("missing_keywords"):
        good.append("JD keywords covered")
    return good[:6] or ["Layout looks tidy"]

def mini_reasons(analysis: Dict, score: int) -> List[str]:
    out = []
    if analysis.get("missing_keywords"):
        out.append("Missing important keywords from the job description.")
    if not analysis.get("has_verbs"):
        out.append("Bullets lack strong action verbs.")
    if not analysis.get("has_dates"):
        out.append("Dates aren't clear for experience/education.")
    if analysis.get("length_words", 0) < 250:
        out.append("Too short; add measurable impact and projects.")
    if analysis.get("length_words", 0) > 900:
        out.append("Too long; focus on impact and trim fluff.")
    if not out:
        out.append("Strong structure; optimize phrasing and quantify impact.")
    return out[:6]
