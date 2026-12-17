"""Domain data models for the question extraction and export pipeline."""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import json
from app.core.config import config


@dataclass
class Option:
    """Represents a single option/alternative within a question."""
    identifier: str  # Original label, e.g. "A", "B", "1"
    index: int       # 1-based numerical position (1 to 5)
    text: str        # Option text content


@dataclass
class ExtractedQuestion:
    """Represents an extracted and reconstructed multiple-choice question."""
    number: Optional[int] = None
    question_text: str = ""
    options: List[Option] = field(default_factory=list)
    raw_answer: str = ""
    correct_answers: List[int] = field(default_factory=list)  # e.g. [1] or [1, 3]
    question_type: str = config.TYPE_MULTIPLE_CHOICE
    time_in_seconds: int = config.DEFAULT_TIME_SECONDS
    confidence: float = 0.0
    is_valid: bool = False
    issues: List[str] = field(default_factory=list)
    spans_pages: bool = False
    page_start: int = 1
    page_end: int = 1

    def to_excel_row(self) -> List[Any]:
        """Maps question data to the exact Excel columns required:
        [Question Text, Question Type, Option 1, Option 2, Option 3, Option 4, Option 5, Correct Answer, Time in seconds, Question Number]
        """
        # Format correct answers as comma separated string, e.g., "1, 3"
        if self.correct_answers:
            correct_str = ", ".join(str(idx) for idx in sorted(self.correct_answers))
        else:
            correct_str = self.raw_answer or ""

        # Build options 1 to 5
        option_cols = ["", "", "", "", ""]
        for opt in self.options:
            if 1 <= opt.index <= config.MAX_OPTIONS:
                option_cols[opt.index - 1] = opt.text

        return [
            self.question_text,
            self.question_type,
            option_cols[0],
            option_cols[1],
            option_cols[2],
            option_cols[3],
            option_cols[4],
            correct_str,
            self.time_in_seconds,
            self.number if self.number is not None else "",
        ]

    def to_dict(self) -> Dict[str, Any]:
        """Convert question to dictionary for reporting and API responses."""
        return {
            "number": self.number,
            "question_text": self.question_text,
            "question_type": self.question_type,
            "options": [{"identifier": opt.identifier, "index": opt.index, "text": opt.text} for opt in self.options],
            "raw_answer": self.raw_answer,
            "correct_answers": self.correct_answers,
            "time_in_seconds": self.time_in_seconds,
            "confidence": round(self.confidence, 3),
            "is_valid": self.is_valid,
            "issues": self.issues,
            "spans_pages": self.spans_pages,
            "page_start": self.page_start,
            "page_end": self.page_end,
        }


@dataclass
class ExtractionReport:
    """Processing and validation report."""
    filename: str = ""
    total_pages: int = 0
    total_questions_detected: int = 0
    total_questions_exported: int = 0
    total_questions_problematic: int = 0
    questions_without_answer: List[int] = field(default_factory=list)
    questions_with_invalid_answer: List[int] = field(default_factory=list)
    questions_with_too_many_options: List[int] = field(default_factory=list)
    questions_with_insufficient_options: List[int] = field(default_factory=list)
    questions_spanning_pages: List[int] = field(default_factory=list)
    low_confidence_questions: List[int] = field(default_factory=list)
    ocr_pages_used: List[int] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    details: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "filename": self.filename,
            "total_pages": self.total_pages,
            "total_questions_detected": self.total_questions_detected,
            "total_questions_exported": self.total_questions_exported,
            "total_questions_problematic": self.total_questions_problematic,
            "questions_without_answer": self.questions_without_answer,
            "questions_with_invalid_answer": self.questions_with_invalid_answer,
            "questions_with_too_many_options": self.questions_with_too_many_options,
            "questions_with_insufficient_options": self.questions_with_insufficient_options,
            "questions_spanning_pages": self.questions_spanning_pages,
            "low_confidence_questions": self.low_confidence_questions,
            "ocr_pages_used": self.ocr_pages_used,
            "warnings": self.warnings,
            "details": self.details,
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    def to_markdown(self) -> str:
        md = []
        md.append(f"# Relatório de Processamento de Questões")
        md.append(f"**Arquivo:** `{self.filename}`\n")
        md.append("## Estatísticas Gerais\n")
        md.append(f"- **Páginas processadas:** {self.total_pages}")
        md.append(f"- **Questões detectadas:** {self.total_questions_detected}")
        md.append(f"- **Questões exportadas com sucesso:** {self.total_questions_exported}")
        md.append(f"- **Questões com inconsistências / problemáticas:** {self.total_questions_problematic}")
        md.append(f"- **Questões que atravessaram páginas:** {len(self.questions_spanning_pages)} ({self.questions_spanning_pages})")
        md.append(f"- **Páginas com OCR aplicado:** {len(self.ocr_pages_used)} ({self.ocr_pages_used})\n")

        md.append("## Detalhamento de Inconsistências\n")
        if self.questions_without_answer:
            md.append(f"- **Sem resposta identificada ({len(self.questions_without_answer)}):** Questões {self.questions_without_answer}")
        if self.questions_with_invalid_answer:
            md.append(f"- **Resposta aponta para alternativa inexistente ({len(self.questions_with_invalid_answer)}):** Questões {self.questions_with_invalid_answer}")
        if self.questions_with_too_many_options:
            md.append(f"- **Mais de 5 alternativas ({len(self.questions_with_too_many_options)}):** Questões {self.questions_with_too_many_options}")
        if self.questions_with_insufficient_options:
            md.append(f"- **Menos de 2 alternativas ({len(self.questions_with_insufficient_options)}):** Questões {self.questions_with_insufficient_options}")
        if self.low_confidence_questions:
            md.append(f"- **Baixa confiança (< 0.8) ({len(self.low_confidence_questions)}):** Questões {self.low_confidence_questions}")

        if not any([self.questions_without_answer, self.questions_with_invalid_answer, 
                    self.questions_with_too_many_options, self.questions_with_insufficient_options]):
            md.append("Nenhuma inconsistência crítica encontrada.")

        return "\n".join(md)
