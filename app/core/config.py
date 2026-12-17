"""Central configuration for the PDF to Excel conversion system.
Avoids magic numbers and hardcoded values across the codebase.
"""
from dataclasses import dataclass, field
from typing import List, Pattern
import re


@dataclass(frozen=True)
class AppConfig:
    """Application-wide configuration parameters."""
    
    # Timing and option limits
    DEFAULT_TIME_SECONDS: int = 60
    MIN_OPTIONS: int = 2
    MAX_OPTIONS: int = 5
    
    # Question Types
    TYPE_MULTIPLE_CHOICE: str = "Multiple Choice"
    TYPE_CHECKBOX: str = "Checkbox"
    
    # Excel Structure (Exact requested headers and order)
    EXCEL_HEADERS: List[str] = field(default_factory=lambda: [
        "Question Text",
        "Question Type",
        "Option 1",
        "Option 2",
        "Option 3",
        "Option 4",
        "Option 5",
        "Correct Answer",
        "Time in seconds",
        "Question Number",
    ])
    
    # Confidence scoring weights
    CONFIDENCE_QUESTION_FOUND: float = 0.25
    CONFIDENCE_OPTIONS_VALID: float = 0.35
    CONFIDENCE_ANSWER_FOUND: float = 0.25
    CONFIDENCE_ANSWER_MATCHES_OPTIONS: float = 0.15
    
    # OCR fallback threshold (minimum characters per page to consider textual)
    OCR_MIN_CHARS_PER_PAGE: int = 50
    
    # Regex patterns for question detection
    # Matches "Question: 1", "Question 1", "Q1.", "1.", "1 -", etc.
    QUESTION_HEADER_PATTERNS: List[Pattern] = field(default_factory=lambda: [
        re.compile(r"^(?:Question|Questão|Pregunta)\s*[:#\.\-]?\s*(\d+)\b", re.IGNORECASE),
        re.compile(r"^Q(?:uestion)?\s*(\d+)[\.:\s\-]", re.IGNORECASE),
        re.compile(r"^(\d{1,4})\s*[\.\-\)]\s+(?=[A-Z0-9\(\"\'“‘])", re.IGNORECASE),
    ])
    
    # Regex patterns for options (A., A), a., 1., etc.)
    OPTION_PREFIX_PATTERNS: List[Pattern] = field(default_factory=lambda: [
        re.compile(r"^([A-E])[\.\)\:\-]\s*", re.IGNORECASE),
        re.compile(r"^\(([A-E])\)\s*", re.IGNORECASE),
        re.compile(r"^\[([A-E])\]\s*", re.IGNORECASE),
        re.compile(r"^([1-5])[\.\)\:\-]\s*"),
    ])
    
    # Regex patterns for answers
    ANSWER_PATTERNS: List[Pattern] = field(default_factory=lambda: [
        re.compile(r"(?:Correct\s+)?Answers?\s*[:\-\s]+([A-E0-9,\s/and]+)", re.IGNORECASE),
        re.compile(r"(?:Resposta|Gabarito)\s*(?:Correta)?\s*[:\-\s]+([A-E0-9,\s/e]+)", re.IGNORECASE),
        re.compile(r"Answer\s+Key\s*[:\-\s]+([A-E0-9,\s]+)", re.IGNORECASE),
    ])


# Default singleton instance
config = AppConfig()
