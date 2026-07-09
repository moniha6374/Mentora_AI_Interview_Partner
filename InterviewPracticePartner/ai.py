print("******** AI.PY LOADED ********")
import os
import sys
import time
import random
import datetime
import hashlib
import traceback
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")

print("=" * 50)
print("API KEY FOUND:", bool(api_key))
print("FIRST 6:", api_key[:6] if api_key else "None")
print("=" * 50)
if api_key:
    genai.configure(api_key=api_key)

# Try to discover the best supported model dynamically from genai.list_models()
def _discover_model():
    default_model = "gemini-2.5-flash"
    try:
        # Get list of models available via API
        models = [m.name.split("/")[-1] for m in genai.list_models() if "generateContent" in m.supported_generation_methods]
        
        # Prefer flash models since they support dialogue and multimodal (audio) inputs
        preferred = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash", "gemini-3.5-flash", "gemini-3.1-flash-lite"]
        for p in preferred:
            if p in models:
                return p
        
        # If none of preferred are listed, try to find any flash model
        for m in models:
            if "flash" in m:
                return m
                
        if models:
            return models[0]
    except Exception as e:
        try:
            print(f"Warning: Could not list models dynamically: {e}. Defaulting to {default_model}")
        except Exception:
            pass
    return default_model

MODEL_NAME = _discover_model()
try:
    print(f"RESOLVED MODEL NAME: {MODEL_NAME}")
except Exception:
    pass

# Global in-memory caches
_text_cache = {}
_audio_cache = {}

# Safe terminal print helper to prevent UnicodeEncodeError on Windows
def safe_print(msg):
    try:
        print(msg, flush=True)
    except UnicodeEncodeError:
        try:
            enc = sys.stdout.encoding or 'utf-8'
            print(msg.encode(enc, errors='replace').decode(enc), flush=True)
        except Exception:
            try:
                print(msg.encode('ascii', errors='ignore').decode('ascii'), flush=True)
            except Exception:
                pass

# Safe console logging helper
def log_api_call(call_type, prompt_desc, cache_hit=False, attempt=None, elapsed=None, error=None, model=MODEL_NAME):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    
    # Retrieve calling function name from stack trace to pinpoint source
    caller = "Unknown"
    for frame in traceback.extract_stack():
        if "ai.py" not in frame.filename and "traceback" not in frame.filename:
            caller = f"{os.path.basename(frame.filename)}:{frame.name}:{frame.lineno}"
            
    status = "SUCCESS"
    if error:
        status = "FAILED"
    elif cache_hit:
        status = "CACHE_HIT"
        
    details = f"[GEMINI CALL] [{timestamp}] | Caller: {caller} | Type: {call_type} | Model: {model} | Status: {status}"
    if attempt is not None:
        details += f" | Attempt: {attempt}"
    if elapsed is not None:
        details += f" | Elapsed: {elapsed:.2f}s"
        
    safe_print(details)
    safe_print(f"    Details: {prompt_desc}")
    if error:
        safe_print(f"    ERROR Details: {error}")
    safe_print("-" * 50)

# Check if the exception is a temporary rate limit error (can be retried)
def is_temporary_rate_limit_error(e):
    err_msg = str(e).lower()
    
    # Check if this is a 429/ResourceExhausted/QuotaExceeded error
    if "429" not in err_msg and "resource_exhausted" not in err_msg and "quota exceeded" not in err_msg:
        return False
        
    # Exclude daily/permanent limits
    if "perday" in err_msg or "per_day" in err_msg or "daily" in err_msg or "limit: 0" in err_msg:
        return False
        
    # Exclude other permanent errors
    if "not valid" in err_msg or "api_key_invalid" in err_msg or "not supported" in err_msg or "not found" in err_msg:
        return False
        
    return True

def ask_ai(prompt, system_instruction=None, json_mode=False):
    # Construct a unique cache key based on inputs
    hasher = hashlib.sha256()
    hasher.update(prompt.encode("utf-8"))
    hasher.update((system_instruction or "").encode("utf-8"))
    hasher.update(str(json_mode).encode("utf-8"))
    cache_key = hasher.hexdigest()

    prompt_desc = (
        f"Prompt Length: {len(prompt)} chars | "
        f"System Instruction: {(system_instruction[:50] if system_instruction else 'None')}... "
        f"| JSON Mode: {json_mode}"
    )

    if cache_key in _text_cache:
        log_api_call("ask_ai", prompt_desc, cache_hit=True)
        return _text_cache[cache_key]

    max_retries = 5
    initial_delay = 2.0
    backoff_factor = 2.0

    for attempt in range(max_retries + 1):
        t0 = time.time()

        try:
            generation_config = {}
            if json_mode:
                generation_config["response_mime_type"] = "application/json"

            model = genai.GenerativeModel(
                MODEL_NAME,
                system_instruction=system_instruction,
                generation_config=generation_config if generation_config else None,
            )

            response = model.generate_content(prompt)

            elapsed = time.time() - t0

            _text_cache[cache_key] = response.text

            log_api_call(
                "ask_ai",
                prompt_desc,
                attempt=attempt + 1,
                elapsed=elapsed,
            )

            return response.text

        except Exception as e:
            elapsed = time.time() - t0
            error_str = str(e)

            print("\n========== FULL GEMINI ERROR ==========")
            print(repr(e))
            print(error_str)
            print("=======================================\n")

            if is_temporary_rate_limit_error(e) and attempt < max_retries:
                delay = initial_delay * (backoff_factor ** attempt) + random.uniform(0.1, 1.0)

                log_api_call(
                    "ask_ai",
                    prompt_desc,
                    attempt=attempt + 1,
                    elapsed=elapsed,
                    error=f"Retrying in {delay:.2f}s",
                )

                time.sleep(delay)

            else:
                log_api_call(
                    "ask_ai",
                    prompt_desc,
                    attempt=attempt + 1,
                    elapsed=elapsed,
                    error=error_str,
                )
                raise


def transcribe_audio_bytes(audio_bytes, mime_type="audio/wav"):
    """
    Transcribes English speech from raw audio bytes using Gemini.

    - Always instructs Gemini to treat the audio as English speech to prevent
      language mis-detection (e.g. transcribing English as Spanish).
    - Retries up to max_retries times on transient errors.
    - Returns empty string on permanent failure instead of raising.
    """
    hasher = hashlib.sha256()
    hasher.update(audio_bytes)
    audio_hash = hasher.hexdigest()

    prompt_desc = f"Audio Length: {len(audio_bytes)} bytes | MIME: {mime_type}"

    if audio_hash in _audio_cache:
        log_api_call("transcribe_audio_bytes", prompt_desc, cache_hit=True)
        return _audio_cache[audio_hash]

    # ── Explicit English-language transcription prompt ────────────────────
    # We lock the language to English to prevent Gemini from auto-detecting
    # ambient noise or accent patterns as another language (e.g. Spanish).
    # temperature=0.0 ensures deterministic, literal transcription with no creativity.
    TRANSCRIPTION_SYSTEM = (
        "You are a professional English speech-to-text transcription engine. "
        "Your ONLY task is to convert spoken English audio into written English text verbatim. "
        "CRITICAL RULES:\n"
        "1. The speaker is ALWAYS speaking in ENGLISH. Transcribe ONLY in English. NEVER in any other language.\n"
        "2. Do NOT translate. Do NOT switch to Spanish, French, or any other language under any circumstances.\n"
        "3. Do NOT summarize, paraphrase, or interpret — output ONLY the exact words spoken.\n"
        "4. If the audio is unclear or accented, transcribe your best English approximation.\n"
        "5. Return ONLY the transcribed text. No labels, no headings, no explanations, no commentary.\n"
        "6. If there is genuinely no speech at all (complete silence or only noise), return an empty string."
    )

    transcription_prompt = (
        "Transcribe the English speech in this audio recording verbatim. "
        "Output ONLY the exact English words spoken. Nothing else."
    )

    # temperature=0 → fully deterministic, no creative hallucination
    transcription_config = genai.types.GenerationConfig(temperature=0.0)

    max_retries = 5
    initial_delay = 2.0
    backoff_factor = 2.0

    last_error_str = ""

    for attempt in range(max_retries + 1):
        t0 = time.time()
        try:
            model = genai.GenerativeModel(
                MODEL_NAME,
                system_instruction=TRANSCRIPTION_SYSTEM,
                generation_config=transcription_config
            )
            response = model.generate_content([
                {
                    "mime_type": mime_type,
                    "data": audio_bytes
                },
                transcription_prompt
            ])
            elapsed = time.time() - t0
            result = response.text.strip() if response.text else ""

            # If Gemini returned something non-empty, cache and return it
            if result:
                _audio_cache[audio_hash] = result
                log_api_call(
                    "transcribe_audio_bytes", prompt_desc,
                    attempt=attempt + 1, elapsed=elapsed
                )
                return result

            # Empty result — treat as silent audio, cache empty string
            _audio_cache[audio_hash] = ""
            log_api_call(
                "transcribe_audio_bytes", prompt_desc,
                attempt=attempt + 1, elapsed=elapsed,
                error="Empty transcription — no speech detected"
            )
            return ""

        except Exception as e:
            elapsed = time.time() - t0
            last_error_str = str(e)

            if is_temporary_rate_limit_error(e) and attempt < max_retries:
                delay = initial_delay * (backoff_factor ** attempt) + random.uniform(0.1, 1.0)
                log_api_call(
                    "transcribe_audio_bytes",
                    prompt_desc,
                    attempt=attempt + 1,
                    elapsed=elapsed,
                    error=f"Retrying in {delay:.2f}s — {last_error_str}",
                )
                time.sleep(delay)
            else:
                log_api_call(
                    "transcribe_audio_bytes",
                    prompt_desc,
                    attempt=attempt + 1,
                    elapsed=elapsed,
                    error=last_error_str,
                )
                # Do NOT raise — return empty string so caller can display
                # a user-friendly warning instead of crashing the app
                return ""


def generate_recommendations(role, level, evaluation):
    """
    Generates personalised post-interview recommendations based on the
    evaluation results. Returns a dict with a 'recommendations' list and
    an 'overall_readiness' string.
    """
    overall = evaluation.get("overall_score", 0)
    comm    = evaluation.get("communication_score", 0)
    tech    = evaluation.get("technical_score", 0)
    behav   = evaluation.get("behavioral_score", 0)
    summary = evaluation.get("feedback_summary", "")
    areas   = "; ".join(evaluation.get("areas_for_improvement", []))

    RECO_SYSTEM = (
        "You are a senior career coach and interview preparation expert. "
        "Your task is to write clear, actionable, and encouraging post-interview recommendations "
        "based on a candidate's interview evaluation scores and feedback. "
        "Output ONLY a valid JSON object — no markdown, no code fences, no emojis in text fields."
    )

    RECO_PROMPT = (
        f"A candidate just completed a mock interview for the role of {role} at the {level} level.\n\n"
        f"Evaluation Summary:\n"
        f"  Overall Score       : {overall}/10\n"
        f"  Communication Score : {comm}/10\n"
        f"  Technical Score     : {tech}/10\n"
        f"  Behavioral Score    : {behav}/10\n"
        f"  Feedback Summary    : {summary}\n"
        f"  Areas for Improvement: {areas}\n\n"
        "Based on this evaluation, generate personalised recommendations.\n"
        "Return ONLY this exact JSON structure:\n"
        "{\n"
        '  "overall_readiness": "<one of: Not Ready / Needs Practice / Almost Ready / Interview Ready / Exceptional>",\n'
        '  "readiness_detail": "<1-2 sentences explaining the overall readiness level>",\n'
        '  "recommendations": [\n'
        '    {"category": "<category name>", "advice": "<specific actionable advice>"},\n'
        '    ... (5 to 7 recommendations total)\n'
        "  ]\n"
        "}"
    )

    try:
        response_text = ask_ai(RECO_PROMPT, system_instruction=RECO_SYSTEM, json_mode=True)
        cleaned = response_text.strip()
        if cleaned.startswith("```"):
            first_nl = cleaned.find("\n")
            last_bt  = cleaned.rfind("```")
            cleaned  = cleaned[first_nl:last_bt].strip()
        import json
        result = json.loads(cleaned)
        # Validate required keys
        if "recommendations" not in result:
            raise ValueError("Missing 'recommendations' key")
        return result
    except Exception as e:
        safe_print(f"[generate_recommendations] Failed: {e}")
        # Graceful fallback
        readiness = (
            "Exceptional" if overall >= 9 else
            "Interview Ready" if overall >= 7 else
            "Almost Ready"   if overall >= 5 else
            "Needs Practice"  if overall >= 3 else
            "Not Ready"
        )
        return {
            "overall_readiness": readiness,
            "readiness_detail": (
                f"Based on your score of {overall}/10, you are at the '{readiness}' stage. "
                "Continue practicing consistently to improve further."
            ),
            "recommendations": [
                {"category": "Communication", "advice": "Practice structuring your answers using the STAR method (Situation, Task, Action, Result) to communicate more clearly."},
                {"category": "Technical Knowledge", "advice": f"Review core {role} concepts and deepen your understanding of relevant tools, frameworks, and design patterns."},
                {"category": "Behavioral Preparation", "advice": "Prepare 3–5 strong STAR stories covering teamwork, conflict resolution, leadership, and problem-solving."},
                {"category": "Coding Practice", "advice": "Solve at least 3 coding problems daily on platforms like LeetCode or HackerRank, focusing on data structures and algorithms."},
                {"category": "Confidence Building", "advice": "Record yourself answering questions aloud and review the recordings to identify filler words and hesitation patterns."},
                {"category": "Learning Resources", "advice": "Explore role-specific learning paths on Coursera, Udemy, or Google Career Certificates to fill identified knowledge gaps."},
            ]
        }