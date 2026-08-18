from __future__ import annotations

from datetime import datetime
from typing import Any

from src.assessment import score_assessment


def build_scored_result(
    *,
    set_name: str,
    questions: list[dict[str, Any]],
    answer_map: dict[str, Any],
    candidate_name: str,
    candidate_email: str,
    team_name: str,
    employee_id: str,
    cheat_count: int,
    registration_id: str,
    duration_minutes: int,
    attempt_number: int,
    prior_best_percentage: float | None,
) -> dict[str, Any]:
    score_card = score_assessment(questions, answer_map if isinstance(answer_map, dict) else {})

    return {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "candidate_name": candidate_name,
        "candidate_email": candidate_email,
        "team_name": team_name,
        "employee_id": employee_id,
        "set_name": set_name,
        "score": score_card["score"],
        "total": score_card["total"],
        "percentage": score_card["percentage"],
        "level": score_card["level"],
        "cheat_count": cheat_count,
        "answers": score_card["answers"],
        "section_scores": score_card["section_scores"],
        "objective_correct": score_card["objective_correct"],
        "objective_total": score_card["objective_total"],
        "registration_id": registration_id,
        "duration_minutes": duration_minutes,
        "attempt_number": attempt_number,
        "prior_best_percentage": prior_best_percentage,
    }
