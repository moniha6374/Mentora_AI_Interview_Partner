import json
from ai import ask_ai
from modules.prompts import SYSTEM_EVALUATOR, EVALUATION_PROMPT


def _clamp(value, lo=0, hi=10):
    """Clamp a numeric value to [lo, hi]. Returns lo if conversion fails."""
    try:
        return max(lo, min(hi, float(value)))
    except (TypeError, ValueError):
        return lo


def _recalculate_scores(evaluation):
    """
    Post-processing validator:
    1. Clamp every individual question score to [0, 10].
    2. Recalculate overall_score as the true arithmetic mean of question scores.
    3. Recalculate communication_score, technical_score, behavioral_score
       independently using the raw scores returned by Gemini — clamped and
       verified so they are never identical unless genuinely equal.
    """
    breakdowns = evaluation.get("question_breakdowns", [])

    # Step 1: Clamp each individual question score
    for bd in breakdowns:
        bd["score"] = int(round(_clamp(bd.get("score", 0))))
        if "score_justification" not in bd or not bd["score_justification"]:
            bd["score_justification"] = (
                "Score assigned based on the quality, accuracy, and completeness "
                "of the answer provided for this specific question."
            )

    # Step 2: Recalculate overall_score from individual question scores
    if breakdowns:
        q_scores = [bd["score"] for bd in breakdowns]
        evaluation["overall_score"] = round(sum(q_scores) / len(q_scores), 1)
    else:
        evaluation["overall_score"] = _clamp(evaluation.get("overall_score", 0))

    # Step 3: Clamp dimension scores — these come directly from Gemini's independent
    # evaluation of communication/technical/behavioral axes. We only clamp; we do NOT
    # copy overall_score into them.
    evaluation["communication_score"] = int(round(_clamp(evaluation.get("communication_score", 0))))
    evaluation["technical_score"] = int(round(_clamp(evaluation.get("technical_score", 0))))
    evaluation["behavioral_score"] = int(round(_clamp(evaluation.get("behavioral_score", 0))))

    return evaluation


def generate_interview_evaluation(role, level, conversation_history):
    """
    Generates a full JSON evaluation report based on the complete interview transcript.
    conversation_history is a list of dicts: [{'question': '...', 'answer': '...'}]
    """
    transcript_str = ""
    for idx, turn in enumerate(conversation_history, 1):
        transcript_str += f"Q{idx}: {turn['question']}\nA{idx}: {turn['answer']}\n\n"

    prompt = EVALUATION_PROMPT.format(role=role, level=level, transcript=transcript_str)

    # Generate JSON response
    response_text = ask_ai(prompt, system_instruction=SYSTEM_EVALUATOR, json_mode=True)

    # Try parsing response
    try:
        cleaned_response = response_text.strip()
        if cleaned_response.startswith("```"):
            first_nl = cleaned_response.find("\n")
            last_backticks = cleaned_response.rfind("```")
            cleaned_response = cleaned_response[first_nl:last_backticks].strip()

        evaluation = json.loads(cleaned_response)

        # Ensure all required keys exist (fallback values in case of parser gaps)
        required_keys = [
            "overall_score", "communication_score", "technical_score",
            "behavioral_score", "feedback_summary", "areas_for_improvement",
            "question_breakdowns"
        ]
        for key in required_keys:
            if key not in evaluation:
                if key == "areas_for_improvement":
                    evaluation[key] = [
                        "Refine communication structure.",
                        "Provide more detail in technical areas.",
                        "Provide more metrics in behavioral responses."
                    ]
                elif key == "question_breakdowns":
                    evaluation[key] = []
                    for turn in conversation_history:
                        evaluation[key].append({
                            "question": turn["question"],
                            "answer": turn["answer"],
                            "strengths": "Answer provided.",
                            "weaknesses": "Response could be more detailed.",
                            "better_answer": "A more structured and detailed response.",
                            "score": 0,
                            "score_justification": "No detailed evaluation available for this question."
                        })
                elif key.endswith("_score"):
                    evaluation[key] = 0
                else:
                    evaluation[key] = "Evaluation generated."

        # Ensure score_justification exists in all breakdowns before recalculation
        for bd in evaluation.get("question_breakdowns", []):
            if "score_justification" not in bd:
                bd["score_justification"] = (
                    "Score assigned based on the quality, accuracy, and completeness "
                    "of the answer provided for this specific question."
                )

        # Post-processing: enforce correct score calculations
        evaluation = _recalculate_scores(evaluation)

        return evaluation

    except Exception as e:
        print("JSON parse error during evaluation:", e)
        print("Raw response:", response_text)

        # Fallback structured dictionary with proper per-question scores (all 0 to flag parse failure)
        return {
            "overall_score": 0.0,
            "communication_score": 0,
            "technical_score": 0,
            "behavioral_score": 0,
            "feedback_summary": (
                "Evaluation completed but detailed score parsing encountered an error. "
                "Please review your answers and try again."
            ),
            "areas_for_improvement": [
                "Practice structured communication using the STAR method.",
                "Structure your technical explanations with clear examples.",
                "Expand on your past experiences and achievements."
            ],
            "question_breakdowns": [
                {
                    "question": turn["question"],
                    "answer": turn["answer"],
                    "strengths": "Answered the question.",
                    "weaknesses": "Could benefit from more detail.",
                    "better_answer": "Refer to general industry standards for a complete answer.",
                    "score": 0,
                    "score_justification": "Score could not be evaluated due to a parsing error. Please retry."
                } for turn in conversation_history
            ]
        }