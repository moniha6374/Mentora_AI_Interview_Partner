from ai import ask_ai
from modules.prompts import (
    SYSTEM_INTERVIEWER,
    FIRST_QUESTION_PROMPT,
    FOLLOW_UP_PROMPT,
    SYSTEM_INTERVIEWER_WITH_RESUME,
    FIRST_QUESTION_PROMPT_WITH_RESUME,
    FOLLOW_UP_PROMPT_WITH_RESUME,
    CODING_QUESTION_PROMPT,
    CODING_QUESTION_PROMPT_WITH_RESUME,
)


def get_first_question(role, level, resume_context=None):
    """
    Generates the first question of the interview.

    If resume_context is provided (non-empty string), uses the resume-aware
    prompt so the question is personalized to the candidate's background.
    Falls back to the generic prompt when no resume is available.
    """
    if resume_context and resume_context.strip():
        prompt = FIRST_QUESTION_PROMPT_WITH_RESUME.format(
            role=role,
            level=level,
            resume_context=resume_context.strip()
        )
        question = ask_ai(prompt, system_instruction=SYSTEM_INTERVIEWER_WITH_RESUME)
    else:
        prompt = FIRST_QUESTION_PROMPT.format(role=role, level=level)
        question = ask_ai(prompt, system_instruction=SYSTEM_INTERVIEWER)

    return question.strip().strip('"\'')


def get_follow_up_question(role, level, conversation_history, resume_context=None):
    """
    Generates a follow-up question based on the conversation history.
    conversation_history is a list of dicts: [{'question': '...', 'answer': '...'}]

    If resume_context is provided, the follow-up is anchored to the candidate's
    resume in addition to the conversation history.
    """
    history_str = ""
    for turn in conversation_history:
        history_str += f"Interviewer: {turn['question']}\nCandidate: {turn['answer']}\n\n"

    if resume_context and resume_context.strip():
        prompt = FOLLOW_UP_PROMPT_WITH_RESUME.format(
            role=role,
            level=level,
            resume_context=resume_context.strip(),
            history=history_str
        )
        question = ask_ai(prompt, system_instruction=SYSTEM_INTERVIEWER_WITH_RESUME)
    else:
        prompt = FOLLOW_UP_PROMPT.format(role=role, level=level, history=history_str)
        question = ask_ai(prompt, system_instruction=SYSTEM_INTERVIEWER)

    return question.strip().strip('"\'')


def get_coding_question(role, level, conversation_history, resume_context=None):
    """
    Generates a coding challenge question for the coding turns of a Technical interview.
    conversation_history is a list of dicts: [{'question': '...', 'answer': '...'}]

    If resume_context is provided, the question is tailored to the candidate's background.
    """
    history_str = ""
    for turn in conversation_history:
        history_str += f"Interviewer: {turn['question']}\nCandidate: {turn['answer']}\n\n"

    if resume_context and resume_context.strip():
        prompt = CODING_QUESTION_PROMPT_WITH_RESUME.format(
            role=role,
            level=level,
            resume_context=resume_context.strip(),
            history=history_str
        )
        question = ask_ai(prompt, system_instruction=SYSTEM_INTERVIEWER_WITH_RESUME)
    else:
        prompt = CODING_QUESTION_PROMPT.format(
            role=role,
            level=level,
            history=history_str
        )
        question = ask_ai(prompt, system_instruction=SYSTEM_INTERVIEWER)

    return question.strip().strip('"\'')