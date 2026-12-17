"""Document parsing and cross-page continuation reconstruction engine."""
import re
import logging
from typing import List, Optional, Dict, Any
from app.core.config import config
from app.core.models import ExtractedQuestion, Option
from app.extractors.base import PageData
from app.parsers.normalizer import TextNormalizer
from app.parsers.question_detector import QuestionDetector
from app.parsers.option_detector import OptionDetector
from app.parsers.answer_detector import AnswerDetector

logger = logging.getLogger(__name__)


class DocumentParser:
    """Orchestrates parsing of text blocks across pages, handling cross-page continuity,
    statements, alternatives, and answer extraction.
    """

    def __init__(
        self,
        normalizer: Optional[TextNormalizer] = None,
        question_detector: Optional[QuestionDetector] = None,
        option_detector: Optional[OptionDetector] = None,
        answer_detector: Optional[AnswerDetector] = None,
    ):
        self.normalizer = normalizer or TextNormalizer()
        self.question_detector = question_detector or QuestionDetector()
        self.option_detector = option_detector or OptionDetector()
        self.answer_detector = answer_detector or AnswerDetector()

    def parse_pages(self, pages: List[PageData]) -> List[ExtractedQuestion]:
        """Parses a sequential list of pages into a list of complete ExtractedQuestion objects."""
        questions: List[ExtractedQuestion] = []
        
        # State machine tracking
        current_q: Optional[Dict[str, Any]] = None

        def finalize_question():
            nonlocal current_q
            if not current_q:
                return

            # Assemble statement
            statement_raw = "\n".join(current_q["statement_lines"]).strip()
            # Clean and normalize statement
            cleaned_statement = self.normalizer.clean_text(statement_raw)
            # Unwrap sentence line breaks while preserving paragraph separation
            normalized_statement = self.normalizer.normalize_sentence_linebreaks(cleaned_statement)

            # Assemble options
            parsed_options: List[Option] = []
            for opt_dict in current_q["options"]:
                raw_opt_text = " ".join(l.strip() for l in opt_dict["lines"] if l.strip())
                cleaned_opt_text = re.sub(r"\s{2,}", " ", self.normalizer.clean_text(raw_opt_text)).strip()
                parsed_options.append(Option(
                    identifier=opt_dict["identifier"],
                    index=opt_dict["index"],
                    text=cleaned_opt_text
                ))

            # Spans pages check
            spans_pages = current_q["page_start"] != current_q["page_end"]

            eq = ExtractedQuestion(
                number=current_q["number"],
                question_text=normalized_statement,
                options=parsed_options,
                raw_answer=current_q["raw_answer"],
                correct_answers=current_q["correct_answers"],
                question_type=current_q["question_type"],
                time_in_seconds=config.DEFAULT_TIME_SECONDS,
                spans_pages=spans_pages,
                page_start=current_q["page_start"],
                page_end=current_q["page_end"]
            )
            questions.append(eq)
            current_q = None

        for page in pages:
            page_num = page.page_number
            page_text = page.text or ""

            # Pre-filter headers/footers
            page_text = self.normalizer.remove_headers_footers(page_text)

            lines = page_text.split("\n")
            for line in lines:
                line_str = line.strip()
                if not line_str:
                    continue

                # Check if this line starts a new question
                q_match = self.question_detector.match_question_start(line_str)
                if q_match:
                    new_q_num, remaining_statement = q_match
                    finalize_question()
                    current_q = {
                        "number": new_q_num,
                        "statement_lines": [remaining_statement] if remaining_statement else [],
                        "options": [],
                        "raw_answer": "",
                        "correct_answers": [],
                        "question_type": config.TYPE_MULTIPLE_CHOICE,
                        "state": "STATEMENT",
                        "page_start": page_num,
                        "page_end": page_num,
                    }
                    continue

                # Check if line is an answer definition
                is_answer_line = False
                for rx in self.answer_detector.ANSWER_REGEXES:
                    m = rx.search(line_str)
                    if m:
                        raw_ans = m.group(1).strip()
                        correct_indices = self.answer_detector.parse_answer_indices(raw_ans)
                        q_type = config.TYPE_CHECKBOX if len(correct_indices) >= 2 else config.TYPE_MULTIPLE_CHOICE
                        
                        if current_q:
                            current_q["raw_answer"] = raw_ans
                            current_q["correct_answers"] = correct_indices
                            current_q["question_type"] = q_type
                            current_q["state"] = "ANSWER"
                            current_q["page_end"] = page_num
                        is_answer_line = True
                        break

                if is_answer_line:
                    continue

                # Check if line starts an option
                opt_match = self.option_detector._match_option_start(line_str)
                if opt_match and current_q and current_q["state"] != "ANSWER":
                    identifier, opt_content = opt_match
                    idx = self.option_detector.LETTER_MAP.get(identifier)
                    if idx is not None:
                        current_q["options"].append({
                            "identifier": identifier.upper(),
                            "index": idx,
                            "lines": [opt_content] if opt_content else []
                        })
                        current_q["state"] = "OPTION"
                        current_q["page_end"] = page_num
                        continue

                # Regular content line
                if current_q:
                    if current_q["state"] == "STATEMENT":
                        current_q["statement_lines"].append(line_str)
                        current_q["page_end"] = page_num
                    elif current_q["state"] == "OPTION":
                        if current_q["options"]:
                            current_q["options"][-1]["lines"].append(line_str)
                        current_q["page_end"] = page_num
                    elif current_q["state"] == "ANSWER":
                        # Post-answer remarks/explanations can be ignored or logged
                        pass

        # Finalize the last question in the document
        finalize_question()

        return questions
