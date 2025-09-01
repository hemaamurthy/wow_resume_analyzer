# app.py
import os
import time
import base64
import streamlit as st
from datetime import datetime
import pandas as pd

from utils.resume_parser import extract_text_from_file
from utils.ai_scoring import score_resume, build_top_fixes, build_good_things, mini_reasons
from utils.resume_writer import generate_resume

# ---------------- CONFIG ----------------
st.set_page_config(page_title="WOW Resume Analyzer", page_icon="📄", layout="wide")
DATA_DIR = "data"
EMAILS_CSV = os.path.join(DATA_DIR, "emails.csv")
RESUME_DIR = os.path.join(DATA_DIR, "resumes")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(RESUME_DIR, exist_ok=True)

# ---------------- SESSION INIT ------------
def ss_init():
    ss = st.session_state
    ss.setdefault("page", "login")
    ss.setdefault("user_email", None)
    ss.setdefault("resume_bytes", None)
    ss.setdefault("resume_filename", None)
    ss.setdefault("resume_text", "")
    ss.setdefault("job_title", "")
    ss.setdefault("job_desc", "")
    ss.setdefault("job_skills", [])
    ss.setdefault("exp_level", "")
    ss.setdefault("score", None)
    ss.setdefault("analysis", {})
    ss.setdefault("ai_resume", "")
ss_init()

# ---------------- STYLES & ANIMATIONS ------------
def inject_css():
    css = """
    <style>
    .stApp { background: linear-gradient(135deg, #0f1724, #314755); min-height:100vh; }
    .card {
      background: rgba(255,255,255,0.06);
      border-radius:14px;
      padding:20px;
      margin-bottom:18px;
      box-shadow: 0 8px 30px rgba(2,6,23,0.6);
      backdrop-filter: blur(8px);
    }
    .title {
      font-size:44px; font-weight:800;
      background: linear-gradient(90deg,#ffd194,#d16ba5);
      -webkit-background-clip:text; color:transparent;
      margin-bottom:6px;
      animation: fadeIn 1s ease;
    }
    .subtitle { color: #dbeafe; margin-bottom:20px; opacity:0.9; }
    button:hover { transform: scale(1.03); transition: .15s; }
    .glow {
      box-shadow: 0 8px 30px rgba(209,107,165,0.18);
    }
    @keyframes fadeIn { from {opacity:0; transform: translateY(-10px);} to {opacity:1; transform:none;} }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)

inject_css()

# ---------------- UTIL ------------------
def save_email(email: str):
    email = email.strip().lower()
    row = {"email": email, "created_at": datetime.utcnow().isoformat()}
    if os.path.exists(EMAILS_CSV):
        try:
            df = pd.read_csv(EMAILS_CSV)
        except Exception:
            df = pd.DataFrame()
        if email not in df.get("email", []).tolist():
            df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
            df.to_csv(EMAILS_CSV, index=False)
    else:
        pd.DataFrame([row]).to_csv(EMAILS_CSV, index=False)

def save_resume(email: str, filename: str, content: bytes) -> str:
    safe_email = email.replace("@", "_at_")
    user_dir = os.path.join(RESUME_DIR, safe_email)
    os.makedirs(user_dir, exist_ok=True)
    path = os.path.join(user_dir, filename)
    with open(path, "wb") as f:
        f.write(content)
    return path

# ---------------- PAGES -----------------
def page_login():
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("<div style='display:flex;justify-content:space-between;align-items:center;'>"
                "<div><div class='title'>WOW Resume Analyzer</div>"
                "<div class='subtitle'>Get an AI-powered resume score, fixes & rewrite — fast.</div></div>"
                "</div>", unsafe_allow_html=True)

    with st.form("login"):
        email = st.text_input("Enter your email", placeholder="you@domain.com")
        agree = st.checkbox("I agree to save my email for analysis & continuity")
        submitted = st.form_submit_button("Continue")
        if submitted:
            if not email or "@" not in email:
                st.error("Please enter a valid email.")
            elif not agree:
                st.error("Please accept consent.")
            else:
                save_email(email)
                st.session_state.user_email = email.strip().lower()
                st.session_state.page = "upload"
                st.experimental_rerun()
    st.markdown("</div>", unsafe_allow_html=True)

def page_upload():
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.subheader("Step 1 — Upload your English resume (PDF/DOCX) — max 2 MB")
    file = st.file_uploader("", type=["pdf","docx"])
    if file:
        if file.size > 2 * 1024 * 1024:
            st.error("File too large (max 2 MB).")
        else:
            st.success(f"Uploaded {file.name}")
            content = file.read()
            st.session_state.resume_bytes = content
            st.session_state.resume_filename = file.name
            save_resume(st.session_state.user_email, file.name, content)
            # parse text now
            st.session_state.resume_text = extract_text_from_file(file.name, content)

    st.markdown("---")
    st.subheader("Step 2 — Job details (all required)")
    c1, c2 = st.columns(2)
    with c1:
        jt = st.text_input("Job Title", value=st.session_state.job_title)
        jd = st.text_area("Job Description", value=st.session_state.job_desc, height=140)
    with c2:
        skills_raw = st.text_area("Skills required (comma separated)", value=", ".join(st.session_state.job_skills), height=140)
        exp = st.selectbox("Your experience level", ["Select","entry","mid","senior"])
    st.markdown("<small style='opacity:0.85'>Entry: 0-1 yrs | Mid: 2-6 yrs | Senior: 7+ yrs</small>", unsafe_allow_html=True)

    if st.button("Analyze ➜", key="analyze_btn"):
        # validations
        if not st.session_state.resume_text:
            st.error("Please upload a valid resume first.")
            return
        if not jt.strip() or not jd.strip() or not skills_raw.strip() or exp == "Select":
            st.error("Please fill all job fields and select experience.")
            return

        # save fields
        st.session_state.job_title = jt.strip()
        st.session_state.job_desc = jd.strip()
        st.session_state.job_skills = [s.strip() for s in skills_raw.split(",") if s.strip()]
        st.session_state.exp_level = exp

        # animate progress & compute
        progress = st.progress(0)
        for i in range(0, 100, 12):
            progress.progress(i+1)
            time.sleep(0.08)
        score, analysis = score_resume(
            resume_text=st.session_state.resume_text,
            job_title=st.session_state.job_title,
            job_desc=st.session_state.job_desc,
            skills=st.session_state.job_skills,
            exp_level=st.session_state.exp_level
        )
        progress.progress(100)
        st.session_state.score = score
        st.session_state.analysis = analysis
        # go to preview
        st.session_state.page = "preview"
        st.experimental_rerun()

    st.markdown("</div>", unsafe_allow_html=True)

def page_preview():
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    s = st.session_state
    st.markdown(f"<div style='display:flex;justify-content:space-between;align-items:center;'>"
                f"<div><h2 style='margin:0;color:#fff'>Hello, {s.user_email.split('@')[0].title()}</h2>"
                f"<div style='opacity:0.9'>Your quick score preview</div></div>"
                f"<div style='text-align:right'><div style='font-size:40px;font-weight:700'>{s.score or 0}/100</div></div></div>", unsafe_allow_html=True)

    st.markdown("<div style='margin-top:14px;'><em>Small changes will boost this significantly. Ready to see details?</em></div>", unsafe_allow_html=True)

    # blurred teaser
    st.markdown("<div style='margin-top:18px;padding:12px;background:rgba(255,255,255,0.03);border-radius:10px;'>"
                "Detailed checks: ATS keywords, top fixes, line analysis, and an AI rewrite tool.</div>", unsafe_allow_html=True)

    # Let's Dive button
    if st.button("🚀 Let's Dive — Show full analysis"):
        st.session_state.page = "analyze"
        st.experimental_rerun()

    st.markdown("</div>", unsafe_allow_html=True)

def page_analyze():
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    s = st.session_state
    if s.score is None:
        st.warning("No score yet. Upload and analyze a resume first.")
        st.session_state.page = "upload"
        st.experimental_rerun()
        return

    # layout: left sidebar style column + main middle
    left, mid, right = st.columns([1,2,1])

    with left:
        st.markdown("### Snapshot")
        st.metric("Score", f"{s.score}/100")
        st.progress(int(max(1, s.score)))
        st.markdown("#### Top fixes")
        for fx in build_top_fixes(s.analysis):
            st.write("• " + fx)
        st.markdown("#### Completed")
        for g in build_good_things(s.analysis):
            st.write("• " + g)
        st.markdown("#### Missing ATS keywords")
        if s.analysis.get("missing_keywords"):
            st.write(", ".join(s.analysis.get("missing_keywords")[:10]))
        else:
            st.write("None major")

    with mid:
        st.markdown("### Welcome to your detailed review")
        st.write(f"**Good evening, {s.user_email.split('@')[0].title()}** — your resume scored **{s.score} / 100**.")
        st.info("Fix the top 3 items below and re-upload — you’ll see big improvements.")

        st.markdown("#### Why you got this score")
        reasons = mini_reasons(s.analysis, s.score)
        for r in reasons:
            st.markdown(f"- {r}")

        st.markdown("---")
        st.markdown("#### Pro Tips")
        st.success("Quantify your impact — numbers matter.")
        st.success("Include JD keywords in bullets naturally.")
        st.success("Start bullets with strong action verbs (Led, Built, Improved).")

        st.markdown("---")
        if st.button("✍️ Rewrite my resume like a pro"):
            # animate generation progress
            prog = st.progress(0)
            for i in range(0, 100, 20):
                prog.progress(i+10)
                time.sleep(0.12)
            try:
                ai_text = generate_resume(
                    resume_text=s.resume_text,
                    job_title=s.job_title,
                    job_skills=s.job_skills,
                    experience_level=s.exp_level
                )
                s.ai_resume = ai_text
                st.success("AI rewrite generated — check right panel")
            except Exception as e:
                st.error(f"AI generation failed: {e}")

    with right:
        st.markdown("### AI Rewritten Resume (Preview)")
        if s.ai_resume:
            st.code(s.ai_resume[:6000])
            st.download_button("⬇️ Download AI Resume (TXT)", data=s.ai_resume.encode("utf-8"),
                                file_name=f"AI_Resume_{datetime.now().strftime('%Y%m%d_%H%M')}.txt")
        else:
            st.write("Click 'Rewrite my resume like a pro' to generate a suggested rewrite here.")

    st.markdown("</div>", unsafe_allow_html=True)

# Router
if st.session_state.page == "login":
    page_login()
elif st.session_state.page == "upload":
    page_upload()
elif st.session_state.page == "preview":
    page_preview()
else:
    page_analyze()
