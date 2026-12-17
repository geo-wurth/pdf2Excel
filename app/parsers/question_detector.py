"""Question boundary detection and question header parsing."""
import re
from typing import Optional, Tuple
from app.core.config import config


class QuestionDetector:
    """Detects question start markers and extracts the question number."""

    PATTERNS = [
        # Match 'Question: 1', 'Question 1', 'Questão 1', 'Pregunta 1'
        re.compile(r"^(?:Question|Quest[aã]o|Pregunta)\s*[:#\.\-]?\s*(\d+)\b", re.IGNORECASE),
        # Match 'Q1.', 'Q 1:', 'Q1 -'
        re.compile(r"^Q(?:uestion)?\s*(\d+)[\.:\s\-]", re.IGNORECASE),
        # Match '1.', '2.', '10.' at the start of a line followed by capitalized word
        re.compile(r"^(\d{1,4})\s*[\.\-\)]\s+(?=[A-Z0-9\(\"\'“‘])"),
    ]

    def match_question_start(self, line: str) -> Optional[Tuple[int, str]]:
        """Checks if a line begins a new question.
        Returns:
            Tuple of (question_number, remaining_text_on_line) or None if no match.
        """
        line_clean = line.strip()
        for pattern in self.PATTERNS:
            match = pattern.match(line_clean)
            if match:
                try:
                    q_num = int(match.group(1))
                    # Extract the rest of the line after the question marker
                    rest_of_line = line_clean[match.end():].strip()
                    # Clean any leading separators like ':' or '-'
                    rest_of_line = re.sub(r"^[:\.\-\s]+", "", rest_of_line).strip()
                    return q_num, rest_of_line
                except (ValueError, IndexError):
                    continue
        return None
