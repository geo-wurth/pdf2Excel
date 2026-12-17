"""Option / Alternative detection and parsing."""
import re
from typing import List, Tuple, Optional
from app.core.models import Option
from app.core.config import config


class OptionDetector:
    """Detects and parses options/alternatives from question blocks."""

    # Regex to identify the start of an option
    OPTION_START_REGEX = re.compile(
        r"^(?:\(|\[)?([A-Ea-e1-5])(?:\)|\]|\.|\:|\-)\s*(.*)",
        re.MULTILINE
    )

    LETTER_MAP = {
        "A": 1, "B": 2, "C": 3, "D": 4, "E": 5,
        "a": 1, "b": 2, "c": 3, "d": 4, "e": 5,
        "1": 1, "2": 2, "3": 3, "4": 4, "5": 5,
    }

    def parse_options(self, text: str) -> Tuple[str, List[Option]]:
        """Parses options out of text.
        Returns:
            Tuple of (remaining_text_before_first_option, list_of_parsed_options)
        """
        lines = text.split("\n")
        options: List[Option] = []
        question_lines: List[str] = []
        
        current_identifier: Optional[str] = None
        current_index: Optional[int] = None
        current_text_lines: List[str] = []

        def save_current_option():
            nonlocal current_identifier, current_index, current_text_lines
            if current_identifier is not None and current_index is not None:
                opt_text = " ".join(l.strip() for l in current_text_lines if l.strip())
                # Normalize double spaces inside option text
                opt_text = re.sub(r"\s{2,}", " ", opt_text).strip()
                options.append(Option(
                    identifier=current_identifier.upper(),
                    index=current_index,
                    text=opt_text
                ))
            current_identifier = None
            current_index = None
            current_text_lines = []

        inside_options = False

        for line in lines:
            line_str = line.strip()
            if not line_str:
                if inside_options and current_text_lines:
                    current_text_lines.append("")
                elif not inside_options:
                    question_lines.append("")
                continue

            # Check if this line starts a new option
            match = self._match_option_start(line_str)
            if match:
                identifier, opt_content = match
                idx = self.LETTER_MAP.get(identifier)
                if idx is not None:
                    # If this is the first option, switch mode
                    if not inside_options:
                        # Verify that the first option is 'A', 'a', or '1'
                        if identifier.upper() in ["A", "1"] or len(options) == 0:
                            inside_options = True
                    
                    if inside_options:
                        save_current_option()
                        current_identifier = identifier
                        current_index = idx
                        if opt_content:
                            current_text_lines.append(opt_content)
                        continue

            if inside_options:
                current_text_lines.append(line_str)
            else:
                question_lines.append(line_str)

        # Save any remaining pending option
        save_current_option()

        remaining_text = "\n".join(question_lines).strip()
        return remaining_text, options

    def _match_option_start(self, line: str) -> Optional[Tuple[str, str]]:
        """Matches a line against option start patterns."""
        # Pattern 1: A. Text or A) Text or A: Text or A - Text
        m = re.match(r"^([A-Ea-e])[\.\)\:\-]\s*(.*)$", line)
        if m:
            return m.group(1), m.group(2)

        # Pattern 2: (A) Text or [A] Text
        m = re.match(r"^(?:\(|\[)([A-Ea-e])(?:\)|\])\s*(.*)$", line)
        if m:
            return m.group(1), m.group(2)

        # Pattern 3: 1. Text or 1) Text
        m = re.match(r"^([1-5])[\.\)\:\-]\s+(.*)$", line)
        if m:
            return m.group(1), m.group(2)

        return None
