"""Answer detection and mapping module."""
import re
from typing import List, Tuple, Optional
from app.core.config import config


class AnswerDetector:
    """Detects answers and maps them to numerical option positions and question types."""

    LETTER_TO_INDEX = {
        "A": 1, "B": 2, "C": 3, "D": 4, "E": 5,
        "a": 1, "b": 2, "c": 3, "d": 4, "e": 5,
    }

    ANSWER_REGEXES = [
        re.compile(r"^\s*(?:Correct\s+)?Answers?\s*[:\-\s]\s*([A-E0-9,\s/and\+]+)$", re.IGNORECASE),
        re.compile(r"^\s*(?:Resposta|Gabarito)\s*(?:Correta)?\s*[:\-\s]\s*([A-E0-9,\s/e\+]+)$", re.IGNORECASE),
        re.compile(r"^\s*(?:Answer\s+)?Key\s*[:\-]\s*([A-E0-9,\s]+)$", re.IGNORECASE),
    ]

    def extract_answer(self, text: str) -> Tuple[str, List[int], str, str]:
        """Extracts answer from text.
        Returns:
            Tuple of (remaining_text_without_answer, list_of_correct_indices, raw_answer_str, question_type)
        """
        raw_answer = ""
        correct_indices: List[int] = []
        cleaned_lines: List[str] = []

        for line in text.split("\n"):
            line_str = line.strip()
            found_answer_in_line = False

            for rx in self.ANSWER_REGEXES:
                match = rx.search(line_str)
                if match:
                    raw_answer = match.group(1).strip()
                    correct_indices = self.parse_answer_indices(raw_answer)
                    # Remove the answer part from the line
                    remaining_line = rx.sub("", line_str).strip()
                    if remaining_line:
                        cleaned_lines.append(remaining_line)
                    found_answer_in_line = True
                    break

            if not found_answer_in_line:
                cleaned_lines.append(line)

        # Determine type based on count of correct answers
        if len(correct_indices) >= 2:
            q_type = config.TYPE_CHECKBOX
        else:
            q_type = config.TYPE_MULTIPLE_CHOICE

        remaining_text = "\n".join(cleaned_lines).strip()
        return remaining_text, correct_indices, raw_answer, q_type

    def parse_answer_indices(self, raw_str: str) -> List[int]:
        """Parses a string like 'A, C', 'A and B', '3', 'A, D, E' into numerical indices [1, 3], etc."""
        # Find all valid tokens (A-E or 1-5)
        tokens = re.findall(r"\b([A-Ea-e1-5])\b", raw_str)
        indices: List[int] = []
        for t in tokens:
            if t.upper() in self.LETTER_TO_INDEX:
                idx = self.LETTER_TO_INDEX[t]
            elif t.isdigit():
                idx = int(t)
            else:
                continue
            
            if 1 <= idx <= config.MAX_OPTIONS and idx not in indices:
                indices.append(idx)

        return sorted(indices)
