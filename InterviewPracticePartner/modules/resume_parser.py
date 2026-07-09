"""
modules/resume_parser.py

Handles resume file parsing (PDF + DOCX) and AI-powered context extraction.
The extracted context is passed into interview question generation to produce
personalized, resume-aware questions.
"""

import io
from ai import ask_ai

# ---------------------------------------------------------------------------
# Raw text extraction
# ---------------------------------------------------------------------------

def _extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract all text from a PDF using pdfplumber."""
    try:
        import pdfplumber
        text_parts = []
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return "\n".join(text_parts).strip()
    except ImportError:
        raise RuntimeError("pdfplumber is not installed. Run: pip install pdfplumber")
    except Exception as e:
        raise RuntimeError(f"Failed to parse PDF: {e}")


def _extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract all text from a DOCX file using python-docx."""
    try:
        from docx import Document
        doc = Document(io.BytesIO(file_bytes))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs).strip()
    except ImportError:
        raise RuntimeError("python-docx is not installed. Run: pip install python-docx")
    except Exception as e:
        raise RuntimeError(f"Failed to parse DOCX: {e}")


def parse_resume_file(uploaded_file) -> str:
    """
    Accepts a Streamlit UploadedFile object.
    Returns the raw extracted text from the resume.
    Supports PDF and DOCX formats.
    """
    file_bytes = uploaded_file.read()
    filename = uploaded_file.name.lower()

    if filename.endswith(".pdf"):
        return _extract_text_from_pdf(file_bytes)
    elif filename.endswith(".docx") or filename.endswith(".doc"):
        return _extract_text_from_docx(file_bytes)
    else:
        raise ValueError(f"Unsupported file format: {uploaded_file.name}. Please upload a PDF or DOCX file.")


# ---------------------------------------------------------------------------
# AI-powered context extraction
# ---------------------------------------------------------------------------

_RESUME_EXTRACTION_SYSTEM = """You are an expert resume analyst.
Your task is to extract and summarize the key professional information from a resume.
Output your response as plain text (NOT JSON), structured as labeled sections.
Be concise and factual. Do not hallucinate or add information not present in the resume.
Do not use emojis."""

_RESUME_EXTRACTION_PROMPT = """Analyze the following resume and extract the candidate's professional profile.

Resume Text:
{resume_text}

Extract and list the following information clearly, using these exact section labels:

SKILLS:
(List all technical and soft skills mentioned)

PROGRAMMING LANGUAGES:
(List all programming languages)

TECHNOLOGIES & FRAMEWORKS:
(List all technologies, frameworks, libraries, tools)

PROJECTS:
(For each project: name + 1-sentence description of what it does and what technologies were used)

EXPERIENCE:
(For each role: company name, job title, and key responsibilities in 1-2 sentences)

CERTIFICATIONS:
(List all certifications and courses)

EDUCATION:
(Degree, institution, graduation year)

If any section has no information in the resume, write "Not mentioned" for that section.
Keep the total output under 600 words so it fits efficiently into interview prompts."""


def extract_resume_context(raw_text: str) -> str:
    """
    Sends the raw resume text to Gemini and returns a structured,
    AI-summarized context string ready to be injected into interview prompts.
    
    Returns an empty string if extraction fails (graceful fallback).
    """
    if not raw_text or len(raw_text.strip()) < 50:
        return ""

    try:
        prompt = _RESUME_EXTRACTION_PROMPT.format(resume_text=raw_text[:6000])  # cap at 6k chars
        context = ask_ai(prompt, system_instruction=_RESUME_EXTRACTION_SYSTEM)
        return context.strip()
    except Exception as e:
        print(f"[resume_parser] Failed to extract resume context: {e}")
        return ""


def get_resume_context(uploaded_file) -> str:
    """
    End-to-end helper: parse the uploaded file and extract AI context.
    Returns the structured context string, or empty string on failure.
    Call this once when the user uploads a resume; cache result in session state.
    """
    try:
        raw_text = parse_resume_file(uploaded_file)
        if not raw_text:
            return ""
        return extract_resume_context(raw_text)
    except Exception as e:
        print(f"[resume_parser] Error processing resume: {e}")
        return ""
