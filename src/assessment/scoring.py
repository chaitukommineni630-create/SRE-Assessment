from __future__ import annotations

import re
from typing import Any

TYPE_TO_SECTION = {
    "mcq": "core_sre",
    "scenario": "scenario_response",
    "coding": "coding",
    "splunk": "splunk_query",
    "production_support": "production_support",
    "genai_prompt": "genai_prompting",
}


def _normalize_text(value: Any) -> str:
    return str(value or "").strip().lower()


def _tokens(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9_./-]+", text.lower()) if token}


def _score_mcq(question: dict[str, Any], response: str) -> float:
    expected = [_normalize_text(question.get("answer", ""))]
    expected.extend(_normalize_text(item) for item in question.get("alternate_answers", []) if item)
    expected = [item for item in expected if item]
    if not expected:
        return 0.0
    return 1.0 if _normalize_text(response) in expected else 0.0


def _score_keywords(question: dict[str, Any], response: str) -> float:
    response_text = _normalize_text(response)
    if not response_text:
        return 0.0

    expected_keywords = [_normalize_text(item) for item in question.get("expected_keywords", []) if item]
    expected_keywords = [item for item in expected_keywords if item]

    if not expected_keywords:
        return 1.0

    response_tokens = _tokens(response_text)
    matched = 0
    for keyword in expected_keywords:
        keyword_tokens = _tokens(keyword)
        if keyword_tokens:
            if keyword_tokens.issubset(response_tokens):
                matched += 1
        elif keyword in response_text:
            matched += 1

    minimum = int(question.get("min_keyword_matches", 1) or 0)
    if minimum > 0 and matched < minimum:
        return 0.0

    return min(1.0, matched / len(expected_keywords))


def _score_question(question: dict[str, Any], response: str) -> tuple[float, float, str]:
    question_type = str(question.get("type", "mcq")).strip().lower() or "mcq"
    section = TYPE_TO_SECTION.get(question_type, "core_sre")
    max_points = float(question.get("weight", 1) or 1)

    if question_type == "mcq":
        ratio = _score_mcq(question, response)
    else:
        ratio = _score_keywords(question, response)

    earned_points = round(max_points * ratio, 2)
    return earned_points, round(max_points, 2), section


def _derive_level(percentage: float) -> str:
    if percentage >= 80:
        return "Advanced"
    if percentage >= 60:
        return "Intermediate"
    return "Beginner"


def score_assessment(questions: list[dict[str, Any]], answer_map: dict[str, Any]) -> dict[str, Any]:
    normalized_answers: dict[str, str] = {}
    total_points = 0.0
    earned_points = 0.0
    objective_correct = 0

    section_rollups: dict[str, dict[str, float]] = {}
    for question in questions:
        question_id = str(question.get("id"))
        response = str(answer_map.get(question_id, "") or "").strip()
        normalized_answers[question_id] = response

        earned, max_points, section = _score_question(question, response)
        earned_points += earned
        total_points += max_points

        if question.get("type", "mcq") == "mcq" and earned >= max_points:
            objective_correct += 1

        if section not in section_rollups:
            section_rollups[section] = {"earned": 0.0, "max": 0.0}
        section_rollups[section]["earned"] += earned
        section_rollups[section]["max"] += max_points

    percentage = round((earned_points / total_points) * 100, 2) if total_points else 0.0
    section_scores: dict[str, dict[str, float]] = {}
    for section, rollup in section_rollups.items():
        section_max = round(rollup["max"], 2)
        section_earned = round(rollup["earned"], 2)
        section_percentage = round((section_earned / section_max) * 100, 2) if section_max else 0.0
        section_scores[section] = {
            "earned": section_earned,
            "max": section_max,
            "percentage": section_percentage,
        }

    return {
        "answers": normalized_answers,
        "score": round(earned_points, 2),
        "total": round(total_points, 2),
        "percentage": percentage,
        "level": _derive_level(percentage),
        "objective_correct": objective_correct,
        "objective_total": sum(1 for question in questions if question.get("type", "mcq") == "mcq"),
        "section_scores": section_scores,
    }
