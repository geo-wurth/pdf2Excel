"""Validation and confidence scoring engine for extracted questions."""
import logging
from typing import List, Tuple
from app.core.config import config
from app.core.models import ExtractedQuestion

logger = logging.getLogger(__name__)


class QuestionValidator:
    """Validates extracted questions against business rules and computes confidence scores."""

    def __init__(self, app_config=config):
        self.config = app_config

    def validate(self, question: ExtractedQuestion) -> ExtractedQuestion:
        """Validates a single question, records issues, sets is_valid, and calculates confidence."""
        issues: List[str] = []
        score = 0.0

        # 1. Statement validation
        if not question.question_text or len(question.question_text.strip()) < 5:
            issues.append("Question Text is missing or too short.")
        else:
            score += self.config.CONFIDENCE_QUESTION_FOUND

        # 2. Options count validation
        opt_count = len(question.options)
        if opt_count < self.config.MIN_OPTIONS:
            issues.append(f"Insufficient options found: {opt_count} (minimum required is {self.config.MIN_OPTIONS}).")
        elif opt_count > self.config.MAX_OPTIONS:
            issues.append(f"Excessive options found: {opt_count} (maximum allowed is {self.config.MAX_OPTIONS}).")
        else:
            score += self.config.CONFIDENCE_OPTIONS_VALID

        # Check option texts
        for opt in question.options:
            if not opt.text or not opt.text.strip():
                issues.append(f"Option {opt.identifier} has empty content.")

        # 3. Answer presence validation
        if not question.correct_answers:
            issues.append("No valid correct answer identified (UNRESOLVED).")
        else:
            score += self.config.CONFIDENCE_ANSWER_FOUND

            # 4. Answer-to-options compatibility check
            existing_indices = {opt.index for opt in question.options}
            invalid_answers = [ans for ans in question.correct_answers if ans not in existing_indices]
            if invalid_answers:
                issues.append(f"Correct answer(s) {invalid_answers} point to non-existent option(s).")
            else:
                score += self.config.CONFIDENCE_ANSWER_MATCHES_OPTIONS

        # 5. Question Type consistency
        if len(question.correct_answers) >= 2:
            question.question_type = self.config.TYPE_CHECKBOX
        else:
            question.question_type = self.config.TYPE_MULTIPLE_CHOICE

        # 6. Default time enforcement
        question.time_in_seconds = self.config.DEFAULT_TIME_SECONDS

        question.confidence = min(1.0, max(0.0, score))
        question.issues = issues
        # A question is valid if it has no critical issues
        question.is_valid = len(issues) == 0

        return question

    def validate_all(self, questions: List[ExtractedQuestion]) -> List[ExtractedQuestion]:
        """Validates all questions in a list."""
        return [self.validate(q) for q in questions]
