"""Parsers package."""
from app.parsers.normalizer import TextNormalizer
from app.parsers.question_detector import QuestionDetector
from app.parsers.option_detector import OptionDetector
from app.parsers.answer_detector import AnswerDetector
from app.parsers.continuation_detector import DocumentParser

__all__ = [
    "TextNormalizer",
    "QuestionDetector",
    "OptionDetector",
    "AnswerDetector",
    "DocumentParser",
]
