from src.assessment import score_assessment


def test_weighted_scoring_with_mixed_question_types():
    questions = [
        {
            "id": "q1",
            "type": "mcq",
            "question": "SLO stands for?",
            "options": ["Service Level Objective", "System Load Order"],
            "answer": "Service Level Objective",
            "weight": 1,
        },
        {
            "id": "q2",
            "type": "scenario",
            "question": "How would you manage a critical incident?",
            "expected_keywords": ["communication", "impact", "rollback", "timeline"],
            "min_keyword_matches": 2,
            "weight": 3,
        },
        {
            "id": "q3",
            "type": "splunk",
            "question": "Write a query for 5xx count by endpoint",
            "expected_keywords": ["stats", "count", "by", "endpoint"],
            "min_keyword_matches": 2,
            "weight": 2,
        },
    ]

    answers = {
        "q1": "Service Level Objective",
        "q2": "I will start communication, assess impact, and prepare rollback with a timeline.",
        "q3": "index=app | stats count by endpoint",
    }

    result = score_assessment(questions, answers)

    assert result["score"] > 0
    assert result["total"] == 6
    assert result["percentage"] > 70
    assert result["objective_correct"] == 1
    assert "scenario_response" in result["section_scores"]
    assert "splunk_query" in result["section_scores"]
