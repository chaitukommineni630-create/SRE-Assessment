from __future__ import annotations

from typing import Any

SUPPORTED_TYPES = {
    "mcq",
    "scenario",
    "coding",
    "splunk",
    "production_support",
    "genai_prompt",
}


def _to_string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    values: list[str] = []
    for item in value:
        text = str(item).strip()
        if text:
            values.append(text)
    return values


def normalize_question(question: dict[str, Any], fallback_id: int) -> dict[str, Any] | None:
    if not isinstance(question, dict):
        return None

    question_text = str(question.get("question", "")).strip()
    if not question_text:
        return None

    question_type = str(question.get("type", "mcq")).strip().lower() or "mcq"
    if question_type not in SUPPORTED_TYPES:
        question_type = "mcq"

    options = _to_string_list(question.get("options"))
    answer = str(question.get("answer", "")).strip()
    alternate_answers = _to_string_list(question.get("alternate_answers"))

    if options and answer and answer not in options:
        options.append(answer)

    if question_type == "mcq":
        if not options:
            return None
        if not answer and alternate_answers:
            answer = alternate_answers[0]
        if not answer:
            return None

    expected_keywords = _to_string_list(question.get("expected_keywords"))
    if not expected_keywords:
        expected_keywords = _to_string_list(question.get("rubric_keywords"))

    weight_value = question.get("weight", 1)
    try:
        weight = float(weight_value)
    except (TypeError, ValueError):
        weight = 1.0
    if weight <= 0:
        weight = 1.0

    min_keyword_matches = question.get("min_keyword_matches", 1)
    try:
        min_keyword_matches_int = int(min_keyword_matches)
    except (TypeError, ValueError):
        min_keyword_matches_int = 1
    if min_keyword_matches_int < 0:
        min_keyword_matches_int = 0

    normalized = {
        "id": str(question.get("id", fallback_id)),
        "question": question_text,
        "type": question_type,
        "options": options,
        "answer": answer,
        "alternate_answers": alternate_answers,
        "expected_keywords": expected_keywords,
        "min_keyword_matches": min_keyword_matches_int,
        "weight": round(weight, 2),
        "input_mode": "choice" if options else "text",
    }
    return normalized


def normalize_question_set(questions: Any) -> list[dict[str, Any]]:
    if not isinstance(questions, list):
        return []
    normalized_questions: list[dict[str, Any]] = []
    for index, item in enumerate(questions, start=1):
        normalized = normalize_question(item, fallback_id=index)
        if normalized:
            normalized_questions.append(normalized)
    return normalized_questions


def validate_question_set_payload(payload: Any) -> tuple[bool, str]:
    if not isinstance(payload, list):
        return False, "Question set must be a JSON array"

    normalized_questions = normalize_question_set(payload)
    if not normalized_questions:
        return False, "Question set does not contain valid questions"

    if len(normalized_questions) < 5:
        return False, "Question set must contain at least 5 valid questions"

    return True, "ok"
