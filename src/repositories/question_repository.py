from __future__ import annotations

import copy
import json
import os
import random
from typing import Any

from src.assessment import normalize_question_set


class QuestionRepository:
    def __init__(self, upload_folder: str, allowed_extensions: set[str] | None = None):
        self.upload_folder = upload_folder
        self.allowed_extensions = allowed_extensions or {"json"}

    def allowed_file(self, filename: str) -> bool:
        return "." in filename and filename.rsplit(".", 1)[1].lower() in self.allowed_extensions

    def list_question_sets(self) -> list[str]:
        return sorted(
            [
                os.path.splitext(name)[0]
                for name in os.listdir(self.upload_folder)
                if self.allowed_file(name)
            ]
        )

    def read_question_set(self, set_name: str) -> Any:
        file_path = os.path.join(self.upload_folder, f"{set_name}.json")
        if not os.path.exists(file_path):
            return None
        with open(file_path, "r", encoding="utf-8") as handle:
            return json.load(handle)

    def build_exam_question_pool(self, set_name: str, target_count: int = 60, experience_level: str = "associate") -> list[dict[str, Any]]:
        questions = self.read_question_set(set_name)
        if questions is None:
            return []

        base_questions = normalize_question_set(questions)
        if not base_questions:
            return []

        # Filter or prioritize based on experience level difficulty
        if experience_level == "senior":
            matching = [q for q in base_questions if q.get("difficulty") == "senior"]
            other = [q for q in base_questions if q.get("difficulty") != "senior"]
        else:
            matching = [q for q in base_questions if q.get("difficulty") == "associate" or not q.get("difficulty")]
            other = [q for q in base_questions if q.get("difficulty") == "senior"]

        random.shuffle(matching)
        random.shuffle(other)
        ordered_questions = matching + other

        pool: list[dict[str, Any]] = []
        while len(pool) < max(1, target_count):
            pool.extend(copy.deepcopy(ordered_questions))

        pool = pool[:target_count]
        for index, question in enumerate(pool):
            question_copy = copy.deepcopy(question)
            source_id = question_copy.get("id")
            question_copy["source_id"] = source_id
            question_copy["id"] = f"{source_id}-{index + 1}"
            if isinstance(question_copy.get("options"), list):
                question_copy["options"] = list(question_copy["options"])
                random.shuffle(question_copy["options"])
            pool[index] = question_copy

        random.shuffle(pool)
        return pool
