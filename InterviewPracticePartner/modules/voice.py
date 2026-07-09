import streamlit.components.v1 as components
import streamlit as st  # kept for st.session_state access in transcribe()
from ai import transcribe_audio_bytes


def speak(text):
    """
    Speaks the text aloud in the user's browser using client-side Web Speech API.
    Uses a single consistent professional voice for all interview sessions.
    Does not use server-side resources or blocking libraries.
    """
    if not text:
        return

    # Escape quotes and backslashes for safe inclusion in JS string
    escaped_text = (
        text.replace("\\", "\\\\")
            .replace("'", "\\'")
            .replace('"', '\\"')
            .replace("\n", " ")
    )

    js_code = f"""
<script>
if ('speechSynthesis' in window) {{
    window.speechSynthesis.cancel();
    var utterance = new SpeechSynthesisUtterance('{escaped_text}');
    utterance.rate = 1.0;
    utterance.pitch = 1.0;

    // Use a single professional English voice — prefer Google UK English Female
    // for a clear, consistent interviewer persona across all sessions.
    function selectVoice() {{
        var voices = window.speechSynthesis.getVoices();
        var preferred = [
            'Google UK English Female',
            'Microsoft Zira - English (United States)',
            'Samantha',
            'Karen',
            'Moira',
        ];
        var selected = null;
        for (var i = 0; i < preferred.length; i++) {{
            selected = voices.find(function(v) {{ return v.name === preferred[i]; }});
            if (selected) break;
        }}
        // Fallback: first English voice available, otherwise voices[0]
        if (!selected) {{
            selected = voices.find(function(v) {{ return v.lang && v.lang.startsWith('en'); }}) || voices[0];
        }}
        if (selected) {{
            utterance.voice = selected;
        }}
        window.speechSynthesis.speak(utterance);
    }}

    // Voices may not be loaded yet — use onvoiceschanged if needed
    if (window.speechSynthesis.getVoices().length > 0) {{
        selectVoice();
    }} else {{
        window.speechSynthesis.onvoiceschanged = function() {{
            selectVoice();
            window.speechSynthesis.onvoiceschanged = null;
        }};
    }}
}}
</script>
"""
    components.html(js_code, height=0, width=0)


def transcribe(audio_file, max_attempts: int = 2):
    """
    Transcribes an audio file captured by Streamlit's st.audio_input widget.

    Improvements over the original:
    - Always forces audio/wav MIME type (st.audio_input always produces WAV).
    - Instructs Gemini to transcribe in English only — prevents language
      mis-detection (e.g. returning Spanish when the user spoke English).
    - Retries `max_attempts` times internally before giving up.
    - NEVER raises an exception — returns "" and stores a clear, user-friendly
      error message in st.session_state._transcribe_error so the caller can
      show a helpful warning instead of a generic Streamlit crash page.

    Returns:
        str: The English transcription text, or "" on failure.
    """
    # Clear any previous error message
    st.session_state._transcribe_error = ""

    if audio_file is None:
        return ""

    try:
        audio_bytes = audio_file.read()
    except Exception as read_err:
        st.session_state._transcribe_error = (
            "Unable to read the recording. Please stop and record your answer again."
        )
        return ""

    if not audio_bytes or len(audio_bytes) < 512:
        # Very small payloads are almost always empty/corrupt recordings
        st.session_state._transcribe_error = (
            "The recording appears to be empty or too short. "
            "Please record your answer again."
        )
        return ""

    # st.audio_input always produces WAV — always pass audio/wav
    mime_type = "audio/wav"

    for attempt in range(1, max_attempts + 1):
        try:
            result = transcribe_audio_bytes(audio_bytes, mime_type=mime_type)

            if result and result.strip():
                # Successful transcription — clear any residual error
                st.session_state._transcribe_error = ""
                return result.strip()

            # Empty result from a clean call → no speech detected
            if attempt < max_attempts:
                # Give it one more try silently
                continue

            # All attempts returned empty → silent or inaudible recording
            st.session_state._transcribe_error = (
                "Unable to understand the recording. "
                "Please speak clearly and record your answer again."
            )
            return ""

        except Exception as api_err:
            if attempt < max_attempts:
                continue  # retry once more
            st.session_state._transcribe_error = (
                "Unable to process the audio right now. "
                "Please check your connection and try recording again."
            )
            return ""

    # Fallback (should not normally be reached)
    st.session_state._transcribe_error = (
        "Unable to understand the recording. "
        "Please speak clearly and record your answer again."
    )
    return ""