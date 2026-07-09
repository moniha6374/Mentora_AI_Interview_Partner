print("APP.PY IS RUNNING")
import streamlit as st
import pandas as pd
import os
import datetime
from db_store import (
    init_db,
    save_interview_session,
    save_interview_detail,
    get_all_sessions,
    get_session_details,
    clear_all_history
)
from modules.interview import get_first_question, get_follow_up_question, get_coding_question
from modules.feedback import generate_interview_evaluation
from ai import generate_recommendations
from modules.voice import speak, transcribe
from modules.report import generate_pdf
from modules.resume_parser import get_resume_context
from modules.webcam import capture_frame, save_frame_metadata

# Initialize Database
init_db()

def render_live_clock():
    """
    Renders a premium, automatically updating live clock in the browser.
    """
    import datetime
    import streamlit.components.v1 as components
    _now = datetime.datetime.now()
    _live_date = _now.strftime("%d %B %Y")
    _live_time = _now.strftime("%I:%M %p")
    
    js_clock = f"""
    <div style="font-family: 'Inter', sans-serif; background:#FFFFFF; border:1px solid #E5E7EB; border-radius:0.65rem; padding:0.5rem 1rem; display:inline-flex; gap:1.5rem; box-shadow:0 1px 6px rgba(0,0,0,0.05); font-size:0.85rem; font-weight:600; color:#374151; width: max-content; margin: 0; align-items: center; justify-content: center;">
        <span id="live-date">📅 {_live_date}</span>
        <span id="live-time">🕐 {_live_time}</span>
    </div>
    <script>
    function updateClock() {{
        const now = new Date();
        const optionsDate = {{ day: 'numeric', month: 'long', year: 'numeric' }};
        const dateStr = '📅 ' + now.toLocaleDateString('en-GB', optionsDate);
        
        let hours = now.getHours();
        const minutes = String(now.getMinutes()).padStart(2, '0');
        const ampm = hours >= 12 ? 'PM' : 'AM';
        hours = hours % 12;
        hours = hours ? hours : 12;
        const timeStr = '🕐 ' + String(hours).padStart(2, '0') + ':' + minutes + ' ' + ampm;
        
        if (document.getElementById('live-date')) {{
            document.getElementById('live-date').innerText = dateStr;
        }}
        if (document.getElementById('live-time')) {{
            document.getElementById('live-time').innerText = timeStr;
        }}
    }}
    setInterval(updateClock, 1000);
    updateClock();
    </script>
    """
    components.html(js_clock, height=45)

# Page Setup
st.set_page_config(
    page_title="Mentora",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Session State Variables
if "interview_active" not in st.session_state:
    st.session_state.interview_active = False

if "current" not in st.session_state:
    st.session_state.current = 0

if "history" not in st.session_state:
    st.session_state.history = []

if "current_question" not in st.session_state:
    st.session_state.current_question = ""

if "last_spoken_turn" not in st.session_state:
    st.session_state.last_spoken_turn = -1

if "evaluation" not in st.session_state:
    st.session_state.evaluation = None

if "session_id" not in st.session_state:
    st.session_state.session_id = None

if "interview_start_time" not in st.session_state:
    st.session_state.interview_start_time = None

if "interview_end_time" not in st.session_state:
    st.session_state.interview_end_time = None

if "resume_context" not in st.session_state:
    st.session_state.resume_context = ""

if "webcam_frames" not in st.session_state:
    st.session_state.webcam_frames = []

if "landing_done" not in st.session_state:
    st.session_state.landing_done = False

if "user_name" not in st.session_state:
    st.session_state.user_name = ""

if "user_email" not in st.session_state:
    st.session_state.user_email = ""

if "num_coding_questions" not in st.session_state:
    st.session_state.num_coding_questions = 0

if "question_type" not in st.session_state:
    st.session_state.question_type = "conceptual"

if "_transcribe_error" not in st.session_state:
    st.session_state._transcribe_error = ""

if "welcome_spoken" not in st.session_state:
    st.session_state.welcome_spoken = False

if "interview_recommendations" not in st.session_state:
    st.session_state.interview_recommendations = None

# ─────────────────────────────────────────────────────────────────────────────
# DURATION → QUESTION COUNT MAPPING
# ─────────────────────────────────────────────────────────────────────────────
DURATION_MAP = {
    "10 Minutes": 3,
    "15 Minutes": 4,
    "20 Minutes": 5,
    "30 Minutes": 7,
}

# Coding question count per duration for Technical interviews
CODING_COUNT_MAP = {
    3: 1,   # 10 min → 1 coding
    4: 2,   # 15 min → 2 coding
    5: 2,   # 20 min → 2 coding
    7: 2,   # 30 min → 2 coding
}

# ─────────────────────────────────────────────────────────────────────────────
# PREMIUM UI — Vibrant Light/Colorful Theme
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
<style>
    /* ── Global Reset ── */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        background: #F8F9FF;
    }
    [data-testid="stAppViewContainer"] {
        background: linear-gradient(160deg, #F0F4FF 0%, #FFFFFF 60%, #F5F0FF 100%);
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #667EEA 0%, #764BA2 100%) !important;
    }
    [data-testid="stSidebar"] * {
        color: #FFFFFF !important;
    }
    [data-testid="stSidebar"] .stRadio label {
        color: rgba(255,255,255,0.9) !important;
        font-weight: 600;
    }
    [data-testid="stSidebar"] hr {
        border-color: rgba(255,255,255,0.25) !important;
    }
    [data-testid="stSidebar"] button {
        background: rgba(255,255,255,0.18) !important;
        color: #fff !important;
        border: 1px solid rgba(255,255,255,0.35) !important;
        border-radius: 0.5rem !important;
        font-weight: 600 !important;
    }
    [data-testid="stSidebar"] button:hover {
        background: rgba(255,255,255,0.30) !important;
    }

    /* ── Typography ── */
    .main-title {
        font-family: 'Inter', sans-serif;
        font-weight: 900;
        font-size: clamp(1.8rem, 4vw, 2.8rem);
        letter-spacing: -0.03em;
        background: linear-gradient(135deg, #667EEA 0%, #764BA2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 0.25rem;
    }
    .section-header {
        font-family: 'Inter', sans-serif;
        font-weight: 700;
        font-size: 1.1rem;
        color: #374151;
        margin-top: 1.5rem;
        margin-bottom: 0.75rem;
        letter-spacing: -0.01em;
    }

    /* ── Metric Cards ── */
    .metric-card {
        background: #FFFFFF;
        padding: 1.5rem;
        border-radius: 1rem;
        border: 1px solid #E5E7EB;
        text-align: center;
        margin-bottom: 1rem;
        box-shadow: 0 2px 12px rgba(102, 126, 234, 0.08);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 24px rgba(102, 126, 234, 0.16);
    }
    .metric-value {
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(135deg, #667EEA, #764BA2);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    .metric-label {
        font-size: 0.8rem;
        color: #6B7280;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        margin-top: 0.3rem;
        font-weight: 600;
    }

    /* ── Question Card ── */
    .question-card {
        background: linear-gradient(135deg, #FFFFFF 0%, #F8F0FF 100%);
        padding: 2rem;
        border-radius: 1rem;
        border-left: 5px solid #667EEA;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 20px rgba(102, 126, 234, 0.10);
    }
    .coding-question-card {
        background: linear-gradient(135deg, #FFFFFF 0%, #F0FFF8 100%);
        padding: 2rem;
        border-radius: 1rem;
        border-left: 5px solid #10B981;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 20px rgba(16, 185, 129, 0.10);
    }

    /* ── Landing Hero ── */
    .landing-hero {
        background: linear-gradient(135deg, #667EEA 0%, #764BA2 60%, #06B6D4 100%);
        border-radius: 1.5rem;
        padding: 4rem 3rem;
        text-align: center;
        margin-bottom: 2rem;
        position: relative;
        overflow: hidden;
        box-shadow: 0 20px 60px rgba(102, 126, 234, 0.35);
    }
    .landing-hero::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: radial-gradient(circle at 30% 40%, rgba(255,255,255,0.15) 0%, transparent 55%);
        pointer-events: none;
        animation: heroGlow 6s ease-in-out infinite alternate;
    }
    @keyframes heroGlow {
        0%   { transform: scale(1) translateX(0); opacity: 0.8; }
        100% { transform: scale(1.1) translateX(5%); opacity: 1; }
    }
    .landing-title {
        display: block;
        width: 100%;
        font-family: 'Inter', sans-serif;
        font-size: clamp(2.4rem, 6vw, 4rem);
        font-weight: 900;
        letter-spacing: -0.03em;
        line-height: 1.1;
        text-align: center !important;
        color: #FFFFFF;
        margin: 0 auto 1.25rem auto;
        text-shadow: 0 2px 20px rgba(0,0,0,0.15);
    }
    .landing-subtitle {
        display: block;
        width: 100%;
        max-width: 620px;
        font-size: clamp(0.95rem, 2vw, 1.1rem);
        color: rgba(255,255,255,0.88);
        line-height: 1.8;
        text-align: center !important;
        margin: 0 auto 2.5rem auto;
    }

    /* ── Feature Cards ── */
    .feature-card {
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 1rem;
        padding: 1.75rem 1.5rem;
        text-align: center;
        transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
        height: 240px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.05);
    }
    .feature-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 32px rgba(102, 126, 234, 0.18);
        border-color: #667EEA;
    }
    .feature-icon {
        font-size: 2.2rem;
        margin-bottom: 0.75rem;
        display: block;
    }
    .feature-title {
        font-size: 1rem;
        font-weight: 700;
        color: #111827;
        margin-bottom: 0.4rem;
    }
    .feature-desc {
        font-size: 0.875rem;
        color: #6B7280;
        line-height: 1.65;
    }

    /* ── Stat Boxes ── */
    .stat-box {
        border-radius: 1rem;
        padding: 1.5rem 1rem;
        text-align: center;
        transition: transform 0.2s ease;
        box-shadow: 0 4px 18px rgba(0,0,0,0.10);
    }
    .stat-box:hover { transform: translateY(-4px); }
    .stat-number {
        font-size: 2rem;
        font-weight: 900;
        color: #fff;
        letter-spacing: -0.02em;
    }
    .stat-label {
        font-size: 0.78rem;
        color: rgba(255,255,255,0.85);
        text-transform: uppercase;
        letter-spacing: 0.07em;
        margin-top: 0.2rem;
        font-weight: 600;
    }

    /* ── Progress Bar ── */
    [data-testid="stProgress"] > div > div {
        background: linear-gradient(90deg, #667EEA, #764BA2, #06B6D4) !important;
        border-radius: 999px !important;
    }
    [data-testid="stProgress"] > div {
        border-radius: 999px !important;
        background: #E5E7EB !important;
    }

    /* ── Buttons ── */
    .stButton > button[kind="primary"],
    .stButton > button {
        background: linear-gradient(135deg, #667EEA 0%, #764BA2 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 0.65rem !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
        padding: 0.6rem 1.4rem !important;
        transition: transform 0.15s ease, box-shadow 0.15s ease !important;
        box-shadow: 0 4px 14px rgba(102, 126, 234, 0.35) !important;
    }
    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 22px rgba(102, 126, 234, 0.45) !important;
    }
    .stButton > button:disabled {
        background: #E5E7EB !important;
        color: #9CA3AF !important;
        box-shadow: none !important;
        transform: none !important;
    }

    /* ── Profile Badge ── */
    .profile-badge {
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 0.75rem;
        padding: 0.75rem 1.25rem;
        display: inline-flex;
        align-items: center;
        gap: 0.75rem;
        box-shadow: 0 2px 10px rgba(0,0,0,0.07);
    }
    .profile-avatar {
        width: 38px;
        height: 38px;
        border-radius: 50%;
        background: linear-gradient(135deg, #667EEA, #764BA2);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1rem;
        font-weight: 800;
        color: #fff;
        flex-shrink: 0;
    }
    .profile-info-name {
        font-size: 0.9rem;
        font-weight: 700;
        color: #111827;
    }
    .profile-info-email {
        font-size: 0.75rem;
        color: #6B7280;
    }

    /* ── Skipped Badge ── */
    .skipped-badge {
        display: inline-block;
        background: linear-gradient(135deg, #F59E0B, #EF4444);
        color: #FFFFFF;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        text-transform: uppercase;
    }

    /* ── Code Editor Area ── */
    .stTextArea textarea[data-code-editor="true"],
    textarea.code-editor {
        font-family: 'JetBrains Mono', 'Fira Code', 'Courier New', monospace !important;
        font-size: 0.9rem !important;
        background: #1E293B !important;
        color: #E2E8F0 !important;
        border: 2px solid #10B981 !important;
        border-radius: 0.75rem !important;
    }

    /* ── Expanders ── */
    details summary {
        font-weight: 600;
        color: #374151;
    }

    /* ── Info / Warning Boxes ── */
    [data-testid="stAlert"] {
        border-radius: 0.75rem !important;
        border-left-width: 4px !important;
    }
</style>
""", unsafe_allow_html=True)

# =====================================================================
# LANDING PAGE — shown once before the main app
# =====================================================================
if not st.session_state.landing_done:

    # Hero
    st.markdown("""
    <div style="
        width: 100%;
        background: linear-gradient(135deg, #667EEA 0%, #764BA2 60%, #06B6D4 100%);
        border-radius: 1.5rem;
        padding: 4rem 2rem 3.5rem 2rem;
        margin-bottom: 2rem;
        box-sizing: border-box;
        text-align: center;
        box-shadow: 0 20px 60px rgba(102, 126, 234, 0.35);
        position: relative;
        overflow: hidden;
    ">
        <div style="
            position: absolute; top: -40%; left: -30%; width: 160%; height: 160%;
            background: radial-gradient(circle at 35% 45%, rgba(255,255,255,0.14) 0%, transparent 55%);
            pointer-events: none;
        "></div>
        <h1 style="
            font-family: 'Inter', sans-serif;
            font-size: clamp(2.4rem, 6vw, 4rem);
            font-weight: 900;
            letter-spacing: -0.03em;
            line-height: 1.1;
            color: #FFFFFF;
            margin: 0 auto 1.25rem auto;
            text-align: center;
            width: 100%;
            display: block;
            text-shadow: 0 2px 20px rgba(0,0,0,0.15);
        ">Mentora</h1>
        <p style="
            font-family: 'Inter', sans-serif;
            font-size: clamp(0.95rem, 2vw, 1.1rem);
            color: rgba(255,255,255,0.9);
            line-height: 1.8;
            max-width: 580px;
            margin: 0 auto;
            text-align: center;
            display: block;
        ">
            Master every interview with personalized AI guidance.<br>
            Practice smarter, receive instant feedback and build real confidence.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Stats row
    s1, s2, s3, s4 = st.columns(4)
    stat_styles = [
        "linear-gradient(135deg,#667EEA,#764BA2)",
        "linear-gradient(135deg,#06B6D4,#0D9488)",
        "linear-gradient(135deg,#10B981,#059669)",
        "linear-gradient(135deg,#F59E0B,#EF4444)",
    ]
    for col, label_num, label_text, style in zip(
        [s1, s2, s3, s4],
        ["∞", "3", "AI", "PDF"],
        ["Job Roles", "Interview Modes", "Powered Feedback", "Auto Report"],
        stat_styles
    ):
        with col:
            st.markdown(
                f'<div class="stat-box" style="background:{style};">'
                f'<div class="stat-number">{label_num}</div>'
                f'<div class="stat-label">{label_text}</div></div>',
                unsafe_allow_html=True
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # Feature cards
    fc1, fc2, fc3 = st.columns(3)
    features = [
        ("🎯", "Adaptive Questions",
         "The AI dynamically generates follow-up questions based on your exact answers, just like a real interviewer."),
        ("📊", "Detailed Scoring",
         "Receive an overall score plus separate scores for Communication, Technical Knowledge, and Behavioral Structure."),
        ("📄", "Instant PDF Report",
         "A professional performance report is automatically generated after every interview and is ready for download."),
    ]
    for col, (icon, title, desc) in zip([fc1, fc2, fc3], features):
        with col:
            st.markdown(f"""
            <div class="feature-card">
                <div class="feature-icon">{icon}</div>
                <div class="feature-title">{title}</div>
                <div class="feature-desc">{desc}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("<h3 class='section-header'>Get Started — Enter Your Details</h3>", unsafe_allow_html=True)

    lc1, lc2 = st.columns(2)
    with lc1:
        input_name = st.text_input("Your Full Name", placeholder="e.g. Arjun Sharma", key="landing_name_input")
    with lc2:
        input_email = st.text_input("Your Email Address", placeholder="e.g. arjun@example.com", key="landing_email_input")

    st.markdown("<br>", unsafe_allow_html=True)
    btn_col, _ = st.columns([1, 3])
    with btn_col:
        if st.button("Enter the Practice Center", use_container_width=True, type="primary"):
            if not input_name.strip():
                st.warning("Please enter your full name to continue.")
            elif "@" not in input_email or "." not in input_email:
                st.warning("Please enter a valid email address.")
            else:
                st.session_state.user_name = input_name.strip()
                st.session_state.user_email = input_email.strip()
                st.session_state.landing_done = True
                st.rerun()

    st.stop()   # Do not render the rest of the app until landing is completed

# =====================================================================
# MAIN APP — shown only after landing page is submitted
# =====================================================================

# Sidebar Navigation
st.sidebar.markdown("<h2 style='color:#fff;font-weight:800;font-size:1.3rem;letter-spacing:-0.01em;'>🎓 Mentora</h2>", unsafe_allow_html=True)
st.sidebar.markdown("<div style='color:rgba(255,255,255,0.7);font-size:0.8rem;margin-bottom:1rem;'>AI Interview Practice Partner</div>", unsafe_allow_html=True)
menu = st.sidebar.radio("Select Screen", ["Practice Center", "Performance Dashboard"], label_visibility="collapsed")

# Sidebar Administration
st.sidebar.markdown("---")
st.sidebar.markdown("<h3 style='color:#fff;font-weight:700;font-size:0.9rem;text-transform:uppercase;letter-spacing:0.05em;'>System Settings</h3>", unsafe_allow_html=True)
if st.sidebar.button("Clear History"):
    clear_all_history()
    st.sidebar.success("Database records successfully deleted.")
    st.session_state.evaluation = None
    st.session_state.interview_active = False
    st.rerun()

# Sidebar user profile
if st.session_state.user_name:
    st.sidebar.markdown("---")
    _init = st.session_state.user_name[0].upper()
    st.sidebar.markdown(f"""
    <div style="display:flex;align-items:center;gap:0.65rem;padding:0.5rem 0;">
        <div style="width:34px;height:34px;border-radius:50%;background:rgba(255,255,255,0.25);
                    display:flex;align-items:center;justify-content:center;font-weight:800;
                    color:#fff;font-size:0.95rem;flex-shrink:0;">{_init}</div>
        <div>
            <div style="color:#fff;font-weight:700;font-size:0.85rem;">{st.session_state.user_name}</div>
            <div style="color:rgba(255,255,255,0.7);font-size:0.72rem;">{st.session_state.user_email}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# PRACTICE CENTER SCREEN
# ─────────────────────────────────────────────────────────────────────────────
if menu == "Practice Center":

    # ── 1. SETUP STATE ────────────────────────────────────────────────────────
    if not st.session_state.interview_active and st.session_state.evaluation is None:
        # Live date & time
        render_live_clock()
        st.markdown("<h1 class='main-title'>Mentora</h1>", unsafe_allow_html=True)
        st.markdown(
            "<p style='color:#6B7280;font-size:1rem;margin-top:0;margin-bottom:1.5rem;'>"
            "Prepare for your upcoming job interviews with interactive, dynamic sessions "
            "and comprehensive performance reviews.</p>",
            unsafe_allow_html=True
        )

        st.markdown("<h3 class='section-header'>Interview Configuration</h3>", unsafe_allow_html=True)

        col1, col2 = st.columns(2)

        with col1:
            role_options = [
                "Software Engineer", "Sales Representative", "Retail Associate",
                "Data Analyst", "Product Manager", "Customer Service Agent", "Other"
            ]
            selected_role = st.selectbox("Job Role", role_options)
            if selected_role == "Other":
                role = st.text_input("Specify Custom Job Role", placeholder="e.g. Financial Analyst")
            else:
                role = selected_role

            level = st.selectbox("Experience Level", ["Entry-level", "Mid-level", "Senior"])

        with col2:
            format_type = st.selectbox("Interview Focus", ["Technical", "Behavioral", "Mixed"])

            # ── Enhancement 1: Duration Selector ──────────────────────────
            selected_duration = st.selectbox(
                "Interview Duration",
                list(DURATION_MAP.keys()),
                index=1,  # Default: 15 Minutes (4 questions)
                help="Determines how many questions will be asked."
            )
            length = DURATION_MAP[selected_duration]
            st.caption(f"📋 {length} questions will be generated for this session.")

            mode = st.radio("Interaction Mode", ["Chat", "Voice", "Voice + Webcam"])

        # ── Resume Upload ─────────────────────────────────────────────────
        st.markdown("<h3 class='section-header'>Resume Upload (Optional)</h3>", unsafe_allow_html=True)
        st.markdown(
            "<p style='color:#6B7280;font-size:0.9rem;margin-top:-0.5rem;margin-bottom:0.75rem;'>"
            "Upload your resume to receive personalized interview questions based on your skills, "
            "projects, and experience. Supported formats: PDF, DOCX.</p>",
            unsafe_allow_html=True
        )
        uploaded_resume = st.file_uploader(
            "Upload Resume",
            type=["pdf", "docx", "doc"],
            label_visibility="collapsed",
            key="resume_uploader"
        )
        if uploaded_resume is not None:
            _resume_cache_key = f"resume_parsed_{uploaded_resume.name}_{uploaded_resume.size}"
            if _resume_cache_key not in st.session_state:
                with st.spinner("Analysing resume — this takes a few seconds..."):
                    _ctx = get_resume_context(uploaded_resume)
                    st.session_state[_resume_cache_key] = _ctx
                    st.session_state.resume_context = _ctx
            else:
                st.session_state.resume_context = st.session_state[_resume_cache_key]

            if st.session_state.resume_context:
                st.markdown(
                    "<div style='background:linear-gradient(135deg,#ECFDF5,#D1FAE5);border:1px solid #10B981;"
                    "border-radius:0.65rem;padding:0.65rem 1rem;margin-top:0.5rem;"
                    "color:#065F46;font-size:0.875rem;font-weight:700;'>"
                    "✓ Resume loaded — questions will be personalised to your background."
                    "</div>",
                    unsafe_allow_html=True
                )
            else:
                st.warning("Could not extract text from the uploaded file. Generic questions will be used.")
        else:
            st.session_state.resume_context = ""

        st.markdown("---")
        if st.button("Start Interview Session", use_container_width=True):
            if not role.strip():
                st.warning("Please specify a valid job role.")
            else:
                with st.spinner("Initializing interviewer agent..."):
                    # Initialize active session state parameters
                    st.session_state.role = role.strip()
                    st.session_state.level = level
                    st.session_state.format = format_type
                    st.session_state.length = length
                    st.session_state.mode = mode
                    st.session_state.current = 0
                    st.session_state.history = []
                    st.session_state.last_spoken_turn = -1
                    st.session_state.evaluation = None
                    st.session_state.session_id = None
                    st.session_state.interview_start_time = datetime.datetime.now()
                    st.session_state.interview_end_time = None
                    st.session_state.webcam_frames = []
                    st.session_state.question_type = "conceptual"
                    st.session_state._transcribe_error = ""
                    st.session_state.welcome_spoken = False
                    st.session_state.interview_recommendations = None

                    # Determine coding question count for Technical interviews
                    if format_type == "Technical":
                        st.session_state.num_coding_questions = CODING_COUNT_MAP.get(length, 2)
                    else:
                        st.session_state.num_coding_questions = 0

                    # Call Gemini for the first question (resume-aware if context available)
                    try:
                        first_q = get_first_question(
                            st.session_state.role,
                            st.session_state.level,
                            resume_context=st.session_state.resume_context
                        )
                        st.session_state.current_question = first_q
                        st.session_state.interview_active = True
                        st.rerun()
                    except Exception as _start_err:
                        _err_str = str(_start_err).lower()
                        import logging
                        logging.exception("Failed to generate first interview question.")
                        if "429" in _err_str or "resource_exhausted" in _err_str or "quota" in _err_str:
                            st.error(
                                "⚠️ The AI service is temporarily unavailable because the API usage limit "
                                "has been reached. Please try again later or use a different API key."
                            )
                        else:
                            st.error(
                                "⚠️ Unable to connect to the AI service right now. "
                                "Please check your internet connection and try again."
                            )

    # ── 2. ACTIVE INTERVIEW STATE ─────────────────────────────────────────────
    elif st.session_state.interview_active:
        # ── Live Date & Time bar ────────────────────────────────────────────
        render_live_clock()
        st.markdown(
            f"<h1 class='main-title'>Interview: {st.session_state.role}</h1>",
            unsafe_allow_html=True
        )
        st.write(f"Experience Level: {st.session_state.level}  |  Focus: {st.session_state.format}")

        # Progress Tracking
        current_step = st.session_state.current + 1
        total_steps = st.session_state.length
        st.markdown(f"**Question {current_step} of {total_steps}**")
        st.progress(st.session_state.current / total_steps)

        # Determine current question type
        # Last num_coding_questions turns are coding turns for Technical interviews
        num_coding = st.session_state.num_coding_questions
        conceptual_count = total_steps - num_coding
        is_coding_turn = (
            st.session_state.format == "Technical"
            and num_coding > 0
            and st.session_state.current >= conceptual_count
        )
        st.session_state.question_type = "coding" if is_coding_turn else "conceptual"

        # ── AI Interviewer Welcome Introduction (first turn only) ───────────
        if not st.session_state.get("welcome_spoken", False):
            _welcome_text = (
                f"Welcome to Mentora!\n\n"
                f"I'm your AI interviewer for today's interview.\n\n"
                f"I'll be asking you a series of questions based on the interview you've selected.\n\n"
                f"Please answer confidently and take your time.\n\n"
                f"Whenever you're ready, let's begin.\n\n"
                f"I wish you the very best of luck!"
            )
            # Display welcome card on screen — single professional style
            _welcome_html = _welcome_text.replace("\n", "<br>")
            st.markdown(
                "<div style='background:linear-gradient(135deg,#F5F3FF,#EDE9FE);border:1px solid #8B5CF6;"
                "color:#5B21B6;border-radius:0.85rem;padding:1.2rem 1.5rem;"
                "margin-bottom:1rem;font-size:0.95rem;line-height:1.75;font-weight:500;'>"
                "<div style='font-size:1rem;font-weight:800;margin-bottom:0.4rem;'>\U0001f9d1\u200d\U0001f4bc AI Interviewer</div>"
                f"{_welcome_html}"
                "</div>",
                unsafe_allow_html=True
            )
            # Speak the welcome in Voice modes
            if st.session_state.mode in ("Voice", "Voice + Webcam"):
                speak(_welcome_text)
            st.session_state.welcome_spoken = True

        # Automatically speak the question once when loading the turn
        if st.session_state.mode in ("Voice", "Voice + Webcam") and st.session_state.current > st.session_state.last_spoken_turn:
            speak(st.session_state.current_question)
            st.session_state.last_spoken_turn = st.session_state.current

        # ── Question Display ───────────────────────────────────────────────
        if is_coding_turn:
            st.markdown(
                "<div style='display:inline-block;background:linear-gradient(135deg,#10B981,#059669);"
                "color:#fff;font-size:0.75rem;font-weight:700;letter-spacing:0.05em;"
                "padding:0.2rem 0.75rem;border-radius:999px;text-transform:uppercase;"
                "margin-bottom:0.75rem;'>💻 Coding Challenge</div>",
                unsafe_allow_html=True
            )
            st.markdown(f"""
            <div class="coding-question-card">
                <h4 style="color:#059669;margin-top:0;margin-bottom:0.5rem;font-size:0.85rem;
                           text-transform:uppercase;letter-spacing:0.05em;">Coding Problem</h4>
                <p style="color:#111827;font-size:1.1rem;margin:0;font-weight:500;line-height:1.65;">
                    {st.session_state.current_question}
                </p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="question-card">
                <h4 style="color:#667EEA;margin-top:0;margin-bottom:0.5rem;font-size:0.85rem;
                           text-transform:uppercase;letter-spacing:0.05em;">Interviewer Question</h4>
                <p style="color:#111827;font-size:1.15rem;margin:0;font-weight:500;line-height:1.6;">
                    {st.session_state.current_question}
                </p>
            </div>
            """, unsafe_allow_html=True)

        # Audio Playback Control
        if st.session_state.mode == "Voice":
            if st.button("🔊 Repeat Audio Question"):
                speak(st.session_state.current_question)

        st.markdown("<h3 class='section-header'>Your Response</h3>", unsafe_allow_html=True)

        user_answer = ""

        # ── Answer Entry ───────────────────────────────────────────────────
        if st.session_state.mode == "Chat":
            if is_coding_turn:
                # Language selector + code editor
                lang_col, _ = st.columns([1, 3])
                with lang_col:
                    code_lang = st.selectbox(
                        "Programming Language",
                        ["Python", "Java", "C", "C++", "JavaScript"],
                        key=f"lang_select_{st.session_state.current}"
                    )
                st.markdown(
                    f"<div style='color:#059669;font-size:0.8rem;font-weight:700;"
                    f"margin-bottom:0.4rem;'>Writing in: {code_lang}</div>",
                    unsafe_allow_html=True
                )
                user_answer = st.text_area(
                    f"Write your {code_lang} solution here",
                    height=220,
                    placeholder=f"# Write your {code_lang} solution here...\n\ndef solution():\n    pass",
                    key=f"code_input_{st.session_state.current}",
                    help="Use this area as a code editor. Write your solution clearly."
                )
                st.markdown("""
                <style>
                textarea[aria-label*="solution"] {
                    font-family: 'JetBrains Mono','Fira Code','Courier New',monospace !important;
                    font-size: 0.9rem !important;
                    background: #1E293B !important;
                    color: #E2E8F0 !important;
                    border: 2px solid #10B981 !important;
                }
                </style>
                """, unsafe_allow_html=True)
            else:
                user_answer = st.text_area(
                    "Type your response here",
                    height=150,
                    placeholder="Type your full answer to the question...",
                    key=f"chat_input_{st.session_state.current}"
                )

        elif st.session_state.mode == "Voice":
            # ── VOICE MODE ───────────────────────────────────────────────
            st.markdown(
                "<div style='background:linear-gradient(135deg,#F0F4FF,#E8EEFF);border-left:3px solid #667EEA;"
                "border-radius:0.5rem;padding:0.65rem 1rem;margin-bottom:0.6rem;font-size:0.85rem;color:#374151;'>"
                "<strong>\U0001f399\ufe0f Microphone Tips:</strong> Allow microphone access if prompted. "
                "Click the mic icon, speak clearly in English, then click Stop. "
                "Your speech will be converted to text automatically."
                "</div>",
                unsafe_allow_html=True
            )
            # Unique key for Voice mode to prevent conflict with Voice+Webcam
            audio_file = st.audio_input(
                "Record your answer",
                key=f"audio_voice_{st.session_state.current}"
            )

            if audio_file is not None:
                cache_key = f"voice_transcript_{st.session_state.current}"

                # ── Detect if the widget itself has an error (tiny/corrupt payload)
                try:
                    _probe_bytes = audio_file.read()
                    audio_file.seek(0)   # rewind so transcribe() can read again
                    _widget_ok = len(_probe_bytes) >= 512
                except Exception:
                    _probe_bytes = b""
                    _widget_ok = False

                if not _widget_ok:
                    # Widget returned corrupt/empty data — do NOT cache, let user retry
                    st.warning(
                        "\u26a0\ufe0f Unable to understand the recording. "
                        "Please ensure your microphone is working, then click the mic icon and record again."
                    )
                elif cache_key not in st.session_state:
                    with st.spinner("\U0001f504 Converting your speech to text — please wait..."):
                        transcribed_text = transcribe(audio_file)

                    if transcribed_text and transcribed_text.strip():
                        # Good transcription — cache it
                        st.session_state[cache_key] = transcribed_text.strip()
                        st.session_state._transcribe_error = ""
                    else:
                        # Empty/failed — surface error, do NOT cache so user can retry
                        err = st.session_state.get("_transcribe_error", "") or (
                            "Unable to understand the recording. "
                            "Please speak clearly in English and record your answer again."
                        )
                        st.warning(f"\u26a0\ufe0f {err}")

                if cache_key in st.session_state:
                    st.success("\u2705 Speech recognised. Review and edit if needed, then click Submit Answer.")
                    user_answer = st.text_area(
                        "Review and edit your spoken answer",
                        value=st.session_state[cache_key],
                        key=f"voice_edit_{st.session_state.current}",
                        height=150
                    )
            else:
                st.info("\U0001f399\ufe0f Click the microphone icon above to start recording your answer.")
        else:  # ── VOICE + WEBCAM MODE ─────────────────────────────────────
            _wc_col, _voice_col = st.columns([1, 2])

            with _wc_col:
                st.markdown(
                    "<div style='color:#6B7280;font-size:0.8rem;font-weight:700;"
                    "text-transform:uppercase;letter-spacing:0.05em;margin-bottom:0.4rem;'>"
                    "\U0001f4f7 Live Camera Preview</div>",
                    unsafe_allow_html=True
                )
                wc_image = st.camera_input(
                    "Camera",
                    key=f"webcam_{st.session_state.current}",
                    label_visibility="collapsed"
                )
                if wc_image is not None:
                    _frame = capture_frame(wc_image.getvalue())
                    st.session_state.webcam_frames = save_frame_metadata(
                        _frame,
                        st.session_state.current,
                        st.session_state.webcam_frames
                    )

            with _voice_col:
                st.markdown(
                    "<div style='background:linear-gradient(135deg,#F0F4FF,#E8EEFF);border-left:3px solid #667EEA;"
                    "border-radius:0.5rem;padding:0.65rem 1rem;margin-bottom:0.6rem;font-size:0.85rem;color:#374151;'>"
                    "<strong>\U0001f399\ufe0f Tips:</strong> Camera and audio work independently. "
                    "Click the mic icon, speak clearly in English, then click Stop. "
                    "Your speech will be transcribed automatically."
                    "</div>",
                    unsafe_allow_html=True
                )
                # Unique key for Voice+Webcam to prevent conflict with Voice-only mode
                audio_file = st.audio_input(
                    "Record your answer",
                    key=f"audio_webcam_{st.session_state.current}"
                )

                if audio_file is not None:
                    cache_key = f"voice_transcript_{st.session_state.current}"

                    # ── Detect widget-level error (corrupt/empty payload) ──
                    try:
                        _probe_bytes = audio_file.read()
                        audio_file.seek(0)   # rewind for transcribe()
                        _widget_ok = len(_probe_bytes) >= 512
                    except Exception:
                        _probe_bytes = b""
                        _widget_ok = False

                    if not _widget_ok:
                        st.warning(
                            "\u26a0\ufe0f Unable to understand the recording. "
                            "Please ensure your microphone is working, then record again."
                        )
                    elif cache_key not in st.session_state:
                        with st.spinner("\U0001f504 Converting your speech to text — please wait..."):
                            transcribed_text = transcribe(audio_file)

                        if transcribed_text and transcribed_text.strip():
                            st.session_state[cache_key] = transcribed_text.strip()
                            st.session_state._transcribe_error = ""
                        else:
                            err = st.session_state.get("_transcribe_error", "") or (
                                "Unable to understand the recording. "
                                "Please speak clearly in English and record your answer again."
                            )
                            st.warning(f"\u26a0\ufe0f {err}")

                    if cache_key in st.session_state:
                        st.success("\u2705 Speech recognised. Review and edit if needed, then click Submit Answer.")
                        user_answer = st.text_area(
                            "Review and edit your spoken answer",
                            value=st.session_state[cache_key],
                            key=f"voice_edit_wc_{st.session_state.current}",
                            height=130
                        )
                else:
                    st.info("\U0001f399\ufe0f Click the microphone icon above to start recording your answer.")

        # \u2500\u2500 Turn Management Actions \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
        col_actions_1, col_actions_skip, col_actions_2 = st.columns([1.2, 1.2, 5])

        # Helper: advance to next question or finish
        def _submit_turn(answer_text):
            st.session_state.history.append({
                "question": st.session_state.current_question,
                "answer": answer_text
            })

            if st.session_state.current + 1 < st.session_state.length:
                with st.spinner("Analyzing response and preparing next question..."):
                    next_turn_idx = st.session_state.current + 1
                    next_is_coding = (
                        st.session_state.format == "Technical"
                        and st.session_state.num_coding_questions > 0
                        and next_turn_idx >= (st.session_state.length - st.session_state.num_coding_questions)
                    )
                    try:
                        if next_is_coding:
                            next_q = get_coding_question(
                                st.session_state.role,
                                st.session_state.level,
                                st.session_state.history,
                                resume_context=st.session_state.resume_context
                            )
                        else:
                            next_q = get_follow_up_question(
                                st.session_state.role,
                                st.session_state.level,
                                st.session_state.history,
                                resume_context=st.session_state.resume_context
                            )
                        st.session_state.current_question = next_q
                        st.session_state.current += 1
                        # Undo the history append since we couldn't advance cleanly
                        st.rerun()
                    except Exception as _next_err:
                        import logging
                        logging.exception("Failed to generate next interview question.")
                        _err_str = str(_next_err).lower()
                        # Roll back the answer we just appended so state is consistent
                        st.session_state.history.pop()
                        if "429" in _err_str or "resource_exhausted" in _err_str or "quota" in _err_str:
                            st.error(
                                "⚠️ The AI service is temporarily unavailable because the API usage limit "
                                "has been reached. Please try again later or use a different API key."
                            )
                        else:
                            st.error(
                                "⚠️ Unable to connect to the AI service right now. "
                                "Please check your internet connection and try again."
                            )
            else:
                _finish_interview()

        def _finish_interview():
            st.session_state.interview_active = False
            st.session_state.interview_end_time = datetime.datetime.now()
            with st.spinner("Generating post-interview evaluation report..."):
                try:
                    evaluation = generate_interview_evaluation(
                        st.session_state.role,
                        st.session_state.level,
                        st.session_state.history
                    )
                except Exception as _eval_err:
                    import logging
                    logging.exception("Failed to generate interview evaluation.")
                    _err_str = str(_eval_err).lower()
                    # Restore interview state so user doesn't lose their session
                    st.session_state.interview_active = True
                    st.session_state.interview_end_time = None
                    if "429" in _err_str or "resource_exhausted" in _err_str or "quota" in _err_str:
                        st.error(
                            "⚠️ The AI service is temporarily unavailable because the API usage limit "
                            "has been reached. Your answers have been saved. "
                            "Please try finishing the interview again later or use a different API key."
                        )
                    else:
                        st.error(
                            "⚠️ Unable to generate your evaluation right now. "
                            "Your answers have been saved. Please try again."
                        )
                    return

                start_time = st.session_state.interview_start_time.strftime("%I:%M %p")
                end_time = st.session_state.interview_end_time.strftime("%I:%M %p")
                duration_seconds = int(
                    (st.session_state.interview_end_time -
                     st.session_state.interview_start_time).total_seconds()
                )
                duration = f"{duration_seconds // 60}m {duration_seconds % 60}s"

                session_id = save_interview_session(
                    role=st.session_state.role,
                    level=st.session_state.level,
                    start_time=start_time,
                    end_time=end_time,
                    duration=duration,
                    overall_score=evaluation["overall_score"],
                    communication_score=evaluation["communication_score"],
                    technical_score=evaluation["technical_score"],
                    behavioral_score=evaluation["behavioral_score"],
                    feedback_summary=evaluation["feedback_summary"],
                    areas_for_improvement="; ".join(evaluation["areas_for_improvement"])
                )

                for i, turn in enumerate(st.session_state.history):
                    breakdown = evaluation["question_breakdowns"][i] if i < len(evaluation["question_breakdowns"]) else {
                        "strengths": "Answered question.",
                        "weaknesses": "Response details could be richer.",
                        "better_answer": "Refer to guidelines.",
                        "score": 6
                    }
                    feedback_text = (
                        f"Strengths: {breakdown.get('strengths', '')} | "
                        f"Weaknesses: {breakdown.get('weaknesses', '')} | "
                        f"Suggested Improved Answer: {breakdown.get('better_answer', '')}"
                    )
                    save_interview_detail(
                        session_id=session_id,
                        question=turn["question"],
                        answer=turn["answer"],
                        feedback=feedback_text,
                        score=breakdown.get("score", 6)
                    )

                st.session_state.session_id = session_id
                st.session_state.evaluation = evaluation
                # Generate personalised recommendations
                try:
                    _recos = generate_recommendations(
                        st.session_state.role,
                        st.session_state.level,
                        evaluation
                    )
                    st.session_state.interview_recommendations = _recos
                except Exception:
                    st.session_state.interview_recommendations = None
                st.rerun()

        with col_actions_1:
            submit_enabled = bool(user_answer.strip())
            if st.button("Submit Answer", use_container_width=True, disabled=not submit_enabled):
                _submit_turn(user_answer.strip())

        # ── Enhancement 3: Skip Question ──────────────────────────────────
        with col_actions_skip:
            if st.button("Skip Question", use_container_width=True):
                _submit_turn("[SKIPPED]")

        with col_actions_2:
            if st.button("Cancel Interview"):
                st.session_state.interview_active = False
                st.session_state.evaluation = None
                st.rerun()

    # ── 3. EVALUATION SCREEN STATE ────────────────────────────────────────
    elif st.session_state.evaluation is not None:
        render_live_clock()
        st.markdown("<h1 class='main-title'>Interview Performance Report</h1>", unsafe_allow_html=True)
        st.write(f"Role: {st.session_state.role} ({st.session_state.level})")

        eval_data = st.session_state.evaluation
        _overall = float(eval_data.get("overall_score", 0))

        # Performance-Based Result Banner
        if _overall >= 9.0:
            banner_style = "background:linear-gradient(135deg,#ECFDF5,#D1FAE5);border:1px solid #10B981;"
            banner_emoji, banner_title, banner_color, banner_msg = (
                "🎉", "Excellent Work!", "#065F46",
                "You performed exceptionally well. Keep up the great work and continue sharpening your skills!"
            )
        elif _overall >= 7.0:
            banner_style = "background:linear-gradient(135deg,#EFF6FF,#DBEAFE);border:1px solid #3B82F6;"
            banner_emoji, banner_title, banner_color, banner_msg = (
                "🌟", "Great Job!", "#1E3A8A",
                "Strong performance overall. A few areas to polish and you will be interview-ready!"
            )
        elif _overall >= 4.0:
            banner_style = "background:linear-gradient(135deg,#FFFBEB,#FEF3C7);border:1px solid #F59E0B;"
            banner_emoji, banner_title, banner_color, banner_msg = (
                "👍", "Good Effort!", "#92400E",
                "You have a solid foundation. Review the feedback, improve your weaker areas, "
                "and you will achieve even better results in your next interview."
            )
        else:
            banner_style = "background:linear-gradient(135deg,#FEF2F2,#FEE2E2);border:1px solid #EF4444;"
            banner_emoji, banner_title, banner_color, banner_msg = (
                "💪", "Don't Give Up!", "#7F1D1D",
                "Every interview is a learning opportunity. Practice consistently, review the suggested answers, "
                "and you will improve with every attempt."
            )

        st.markdown(
            f"<div style='{banner_style}border-radius:1rem;padding:1.5rem 2rem;"
            f"margin-bottom:1.5rem;text-align:center;box-shadow:0 4px 16px rgba(0,0,0,0.06);'>"
            f"<div style='font-size:2.5rem;margin-bottom:0.5rem;'>{banner_emoji}</div>"
            f"<div style='font-size:1.3rem;font-weight:800;color:{banner_color};margin-bottom:0.4rem;'>"
            f"{banner_title}</div>"
            f"<div style='color:{banner_color};opacity:0.85;font-size:0.95rem;line-height:1.7;'>"
            f"{banner_msg}</div></div>",
            unsafe_allow_html=True
        )

        # Performance Metrics
        st.markdown("<h3 class='section-header'>Performance Metrics</h3>", unsafe_allow_html=True)
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)

        for col, value, label in zip(
            [col_m1, col_m2, col_m3, col_m4],
            [
                eval_data.get('overall_score', 0),
                eval_data.get('communication_score', 0),
                eval_data.get('technical_score', 0),
                eval_data.get('behavioral_score', 0)
            ],
            ["Overall Score", "Communication", "Technical Knowledge", "Behavioral Structure"]
        ):
            with col:
                st.markdown(
                    f"<div class='metric-card'>"
                    f"<div class='metric-value'>{value}/10</div>"
                    f"<div class='metric-label'>{label}</div></div>",
                    unsafe_allow_html=True
                )

        # Feedback Analysis
        col_feedback_left, col_feedback_right = st.columns(2)
        with col_feedback_left:
            st.markdown("<h3 class='section-header'>Evaluation Summary</h3>", unsafe_allow_html=True)
            st.info(eval_data.get('feedback_summary', 'No summary feedback available.'))
        with col_feedback_right:
            st.markdown("<h3 class='section-header'>Areas for Improvement</h3>", unsafe_allow_html=True)
            for improvement in eval_data.get('areas_for_improvement', []):
                st.markdown(f"- {improvement}")

        # ── Recommendations Section ──────────────────────────────────────────
        recos = st.session_state.get("interview_recommendations")
        if recos:
            st.markdown("<h3 class='section-header'>Recommendations</h3>", unsafe_allow_html=True)
            
            readiness = recos.get("overall_readiness", "—")
            readiness_detail = recos.get("readiness_detail", "")
            
            # Show a premium banner for overall readiness
            st.markdown(
                f"<div style='background:linear-gradient(135deg,#F5F3FF,#EDE9FE);border-left:5px solid #8B5CF6;"
                f"border-radius:0.75rem;padding:1rem 1.5rem;margin-bottom:1.5rem;"
                f"box-shadow:0 2px 10px rgba(139,92,246,0.08);'>"
                f"<div style='color:#5B21B6;font-weight:800;font-size:1.05rem;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:0.3rem;'>Overall Readiness Level</div>"
                f"<div style='color:#7C3AED;font-weight:900;font-size:1.6rem;margin-bottom:0.4rem;'>{readiness}</div>"
                f"<div style='color:#4B5563;font-size:0.92rem;line-height:1.6;'>{readiness_detail}</div>"
                f"</div>",
                unsafe_allow_html=True
            )
            
            # Display Recommendations
            reco_list = recos.get("recommendations", [])
            for reco in reco_list:
                cat = reco.get("category", "")
                advice = reco.get("advice", "")
                st.markdown(
                    f"<div style='background:#FFFFFF;border:1px solid #E5E7EB;border-radius:0.65rem;"
                    f"padding:0.85rem 1.2rem;margin-bottom:0.75rem;box-shadow:0 1px 4px rgba(0,0,0,0.02);'>"
                    f"<span style='display:inline-block;background:#EDE9FE;color:#6D28D9;font-size:0.72rem;"
                    f"font-weight:800;padding:0.15rem 0.5rem;border-radius:999px;text-transform:uppercase;"
                    f"margin-bottom:0.4rem;'>{cat}</span>"
                    f"<div style='color:#374151;font-size:0.9rem;line-height:1.65;'>{advice}</div>"
                    f"</div>",
                    unsafe_allow_html=True
                )

        # Detailed Question Breakdown
        st.markdown("---")
        st.markdown("<h3 class='section-header'>Detailed Answer Breakdown</h3>", unsafe_allow_html=True)

        for idx, breakdown in enumerate(eval_data.get('question_breakdowns', []), 1):
            with st.expander(
                f"Question {idx}: {breakdown.get('question', '')[:65]}... (Score: {breakdown.get('score', 0)}/10)"
            ):
                st.markdown(f"**Question Asked:** {breakdown.get('question', '')}")

                # Answer — show Skipped badge if applicable
                _ans = breakdown.get('answer', '')
                if _ans == "[SKIPPED]":
                    st.markdown(
                        "**Answer Submitted:** <span class='skipped-badge'>⏭ Skipped</span>",
                        unsafe_allow_html=True
                    )
                else:
                    st.markdown(f"**Answer Submitted:** {_ans}")

                # Score + Justification
                _q_score = breakdown.get('score', 0)
                _q_justification = breakdown.get('score_justification', '')
                st.markdown(
                    f"<div style='background:linear-gradient(135deg,#F8F9FF,#EFF6FF);"
                    f"border-left:4px solid #667EEA;border-radius:0.65rem;"
                    f"padding:0.85rem 1.1rem;margin:0.75rem 0;'>"
                    f"<div style='color:#667EEA;font-weight:800;font-size:0.95rem;"
                    f"margin-bottom:0.3rem;'>Score: {_q_score}/10</div>"
                    f"<div style='color:#374151;font-size:0.875rem;line-height:1.65;'>"
                    f"<strong>Reason:</strong> {_q_justification}</div></div>",
                    unsafe_allow_html=True
                )
                st.markdown(f"**Strengths:** {breakdown.get('strengths', '')}")
                st.markdown(f"**Weaknesses:** {breakdown.get('weaknesses', '')}")
                st.markdown(f"**Suggested Improved Answer:** {breakdown.get('better_answer', '')}")

        # Action Options
        st.markdown("---")
        col_end_1, col_end_2 = st.columns(2)

        with col_end_1:
            _pdf_start_dt = st.session_state.get("interview_start_time")
            _pdf_end_dt = st.session_state.get("interview_end_time")
            _pdf_date = _pdf_start_dt.strftime("%d %B %Y") if _pdf_start_dt else datetime.datetime.now().strftime("%d %B %Y")
            _pdf_start_str = _pdf_start_dt.strftime("%I:%M %p") if _pdf_start_dt else "—"
            _pdf_end_str = _pdf_end_dt.strftime("%I:%M %p") if _pdf_end_dt else "—"
            if _pdf_start_dt and _pdf_end_dt:
                _pdf_dur_secs = int((_pdf_end_dt - _pdf_start_dt).total_seconds())
                _pdf_dur_str = f"{_pdf_dur_secs // 60}m {_pdf_dur_secs % 60}s"
            else:
                _pdf_dur_str = "—"

            pdf_filename = f"report_session_{st.session_state.session_id}.pdf"
            generate_pdf(
                pdf_filename,
                st.session_state.role,
                st.session_state.level,
                eval_data,
                candidate_name=st.session_state.user_name,
                candidate_email=st.session_state.user_email,
                interview_date=_pdf_date,
                interview_time=_pdf_start_str,
                interview_end_time=_pdf_end_str,
                interview_duration=_pdf_dur_str,
                recommendations=st.session_state.interview_recommendations
            )

            with open(pdf_filename, "rb") as pdf_file:
                st.download_button(
                    "📥 Download PDF Report",
                    pdf_file,
                    file_name=f"Interview_Practice_Report_{st.session_state.role.replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )

        with col_end_2:
            if st.button("Start New Practice Session", use_container_width=True):
                st.session_state.evaluation = None
                st.session_state.interview_active = False
                st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# PERFORMANCE DASHBOARD SCREEN
# ─────────────────────────────────────────────────────────────────────────────
else:
    render_live_clock()
    # Profile badge
    _avatar_initial = st.session_state.user_name[0].upper() if st.session_state.user_name else "U"
    _dash_left, _dash_right = st.columns([3, 1])
    with _dash_left:
        st.markdown("<h1 class='main-title'>Performance Dashboard</h1>", unsafe_allow_html=True)
        st.markdown(
            "<p style='color:#6B7280;font-size:1rem;'>Review your historical mock interview "
            "performances and track improvements over time.</p>",
            unsafe_allow_html=True
        )
    with _dash_right:
        st.markdown(f"""
        <div style="display:flex;justify-content:flex-end;padding-top:0.5rem;">
          <div class="profile-badge">
            <div class="profile-avatar">{_avatar_initial}</div>
            <div>
              <div class="profile-info-name">{st.session_state.user_name}</div>
              <div class="profile-info-email">{st.session_state.user_email}</div>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

    _now = datetime.datetime.now()
    sessions_for_header = get_all_sessions()
    if sessions_for_header:
        _latest = sessions_for_header[0]
        _db_start = _latest[4]
        _db_end   = _latest[5]
        _db_dur   = _latest[6]
        _db_date_raw = str(_latest[3] or "")[:10]
        try:
            import datetime as _dt
            _db_date_parsed = _dt.datetime.strptime(_db_date_raw, "%Y-%m-%d").strftime("%d %B %Y")
        except Exception:
            _db_date_parsed = _db_date_raw
        _display_date     = _db_date_parsed if _db_date_parsed else _now.strftime("%d %B %Y")
        _display_start    = _db_start or "—"
        _display_end      = _db_end or "—"
        _display_duration = _db_dur or "—"
    else:
        _start_dt = st.session_state.get("interview_start_time")
        _end_dt   = st.session_state.get("interview_end_time")
        _display_date     = _start_dt.strftime("%d %B %Y") if _start_dt else _now.strftime("%d %B %Y")
        _display_start    = _start_dt.strftime("%I:%M %p") if _start_dt else "—"
        _display_end      = _end_dt.strftime("%I:%M %p") if _end_dt else "—"
        if _start_dt and _end_dt:
            _dur_s = int((_end_dt - _start_dt).total_seconds())
            _display_duration = f"{_dur_s // 60}m {_dur_s % 60}s"
        else:
            _display_duration = "—"

    _dash_name = st.session_state.user_name or "—"
    _dash_email = st.session_state.user_email or "—"
    st.markdown(f"""
    <div style="background:#FFFFFF;border:1px solid #E5E7EB;border-radius:1rem;
                padding:1rem 1.5rem;margin:1rem 0 1.5rem 0;display:flex;flex-wrap:wrap;gap:2rem;
                box-shadow:0 2px 10px rgba(0,0,0,0.05);">
        <div>
            <div style="color:#9CA3AF;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.07em;font-weight:600;">Candidate Name</div>
            <div style="color:#111827;font-weight:700;font-size:1rem;margin-top:0.2rem;">{_dash_name}</div>
        </div>
        <div>
            <div style="color:#9CA3AF;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.07em;font-weight:600;">Email Address</div>
            <div style="color:#111827;font-weight:700;font-size:1rem;margin-top:0.2rem;">{_dash_email}</div>
        </div>
        <div>
            <div style="color:#9CA3AF;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.07em;font-weight:600;">Interview Date</div>
            <div style="color:#111827;font-weight:700;font-size:1rem;margin-top:0.2rem;">{_display_date}</div>
        </div>
        <div>
            <div style="color:#9CA3AF;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.07em;font-weight:600;">Start Time</div>
            <div style="color:#111827;font-weight:700;font-size:1rem;margin-top:0.2rem;">{_display_start}</div>
        </div>
        <div>
            <div style="color:#9CA3AF;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.07em;font-weight:600;">End Time</div>
            <div style="color:#111827;font-weight:700;font-size:1rem;margin-top:0.2rem;">{_display_end}</div>
        </div>
        <div>
            <div style="color:#9CA3AF;font-size:0.72rem;text-transform:uppercase;letter-spacing:0.07em;font-weight:600;">Duration</div>
            <div style="font-weight:700;font-size:1rem;margin-top:0.2rem;
                        background:linear-gradient(135deg,#667EEA,#764BA2);
                        -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                        background-clip:text;">{_display_duration}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    sessions = get_all_sessions()

    if not sessions:
        st.info("No practice session data found yet. Start practicing in the Practice Center!")
    else:
        df_cols = [
            "id", "role", "level", "date", "start_time", "end_time", "duration",
            "overall_score", "communication_score", "technical_score", "behavioral_score",
            "feedback_summary", "areas_for_improvement"
        ]
        df = pd.DataFrame(sessions, columns=df_cols)

        # Display Metrics Block
        col_d1, col_d2, col_d3, col_d4, col_d5 = st.columns(5)

        for col, value, label in zip(
            [col_d1, col_d2, col_d3, col_d4, col_d5],
            [
                len(df),
                f"{df['overall_score'].mean():.1f}",
                f"{df['communication_score'].mean():.1f}",
                f"{df['technical_score'].mean():.1f}",
                f"{df['behavioral_score'].mean():.1f}",
            ],
            ["Total Sessions", "Avg Score /10", "Avg Communication", "Avg Technical", "Avg Behavioral"]
        ):
            with col:
                st.markdown(
                    f"<div class='metric-card'>"
                    f"<div class='metric-value'>{value}</div>"
                    f"<div class='metric-label'>{label}</div></div>",
                    unsafe_allow_html=True
                )

        # Score Progression Chart
        st.markdown("<h3 class='section-header'>Score Trends</h3>", unsafe_allow_html=True)
        df_chron = df.iloc[::-1].copy()
        df_chron["Session"] = range(1, len(df_chron) + 1)
        chart_data = df_chron[["Session", "overall_score", "communication_score", "technical_score", "behavioral_score"]].set_index("Session")
        chart_data.columns = ["Overall Score", "Communication", "Technical Knowledge", "Behavioral Structure"]
        st.line_chart(chart_data, height=300)

        # History Table
        st.markdown("<h3 class='section-header'>Practice Session History</h3>", unsafe_allow_html=True)
        df_display = df[["id", "date", "role", "level", "overall_score"]].copy()
        df_display.columns = ["Session ID", "Date", "Role", "Level", "Overall Score"]
        st.dataframe(df_display, use_container_width=True, hide_index=True)

        # Drill-Down
        st.markdown("<h3 class='section-header'>Drill-Down Session Details</h3>", unsafe_allow_html=True)
        session_id_to_view = st.selectbox(
            "Select past session to inspect details",
            options=df["id"].tolist(),
            format_func=lambda x: f"Session {x} — {df[df['id'] == x]['role'].values[0]} ({df[df['id'] == x]['level'].values[0]})"
        )

        if session_id_to_view:
            selected_row = df[df["id"] == session_id_to_view].iloc[0]

            st.markdown(f"**Session Score:** {selected_row['overall_score']}/10")
            st.markdown(f"**Date:** {selected_row['date']}")
            st.info(f"**Summary:** {selected_row['feedback_summary']}")

            improvements_list = selected_row['areas_for_improvement'].split("; ")
            st.markdown("**Areas for Improvement:**")
            for imp in improvements_list:
                st.markdown(f"- {imp}")

            details = get_session_details(session_id_to_view)

            st.markdown(
                "<h4 style='color:#374151;margin-top:1rem;font-weight:700;'>Questions and Feedback</h4>",
                unsafe_allow_html=True
            )
            for idx, item in enumerate(details, 1):
                q, a, f, s = item
                with st.expander(f"Question {idx} (Score: {s}/10)"):
                    st.markdown(f"**Question Asked:** {q}")

                    # Skipped badge in dashboard drill-down
                    if a == "[SKIPPED]":
                        st.markdown(
                            "**Answer Submitted:** <span class='skipped-badge'>⏭ Skipped</span>",
                            unsafe_allow_html=True
                        )
                    else:
                        st.markdown(f"**Answer Submitted:** {a}")

                    st.markdown(f"**AI Analysis:** {f}")

            # Reconstruct evaluation for PDF
            pdf_filename = f"report_session_{session_id_to_view}.pdf"
            reconstructed_evaluation = {
                "overall_score": int(selected_row["overall_score"]),
                "communication_score": int(selected_row["communication_score"]),
                "technical_score": int(selected_row["technical_score"]),
                "behavioral_score": int(selected_row["behavioral_score"]),
                "feedback_summary": selected_row["feedback_summary"],
                "areas_for_improvement": improvements_list,
                "question_breakdowns": []
            }

            for item in details:
                q, a, f, s = item
                strengths = weaknesses = better_answer = ""
                parts = f.split(" | ")
                for part in parts:
                    if part.startswith("Strengths: "):
                        strengths = part.replace("Strengths: ", "")
                    elif part.startswith("Weaknesses: "):
                        weaknesses = part.replace("Weaknesses: ", "")
                    elif part.startswith("Suggested Improved Answer: "):
                        better_answer = part.replace("Suggested Improved Answer: ", "")

                reconstructed_evaluation["question_breakdowns"].append({
                    "question": q,
                    "answer": a,
                    "strengths": strengths,
                    "weaknesses": weaknesses,
                    "better_answer": better_answer,
                    "score": s
                })

            _dr_date = str(selected_row.get("date", ""))[:10] if selected_row.get("date") else "—"
            _dr_start = selected_row.get("start_time") or "—"
            _dr_end = selected_row.get("end_time") or "—"
            _dr_dur = selected_row.get("duration") or "—"
            generate_pdf(
                pdf_filename,
                selected_row["role"],
                selected_row["level"],
                reconstructed_evaluation,
                candidate_name=st.session_state.user_name,
                candidate_email=st.session_state.user_email,
                interview_date=_dr_date,
                interview_time=_dr_start,
                interview_end_time=_dr_end,
                interview_duration=_dr_dur
            )

            with open(pdf_filename, "rb") as pdf_file:
                st.download_button(
                    "📥 Download PDF Report for this Session",
                    pdf_file,
                    file_name=f"Interview_Practice_Report_{selected_row['role'].replace(' ', '_')}_{session_id_to_view}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )