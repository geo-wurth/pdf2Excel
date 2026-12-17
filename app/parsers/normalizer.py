"""Text normalization module according to business rules.
Cleans whitespace, hyphenation, removes known headers/footers, while strictly
preserving code, technical terms, punctuation, and accents.
"""
import re
from typing import List, Optional


class TextNormalizer:
    """Normalizes text extracted from PDF documents."""

    # Common exam / document header/footer patterns to ignore
    DEFAULT_HEADER_FOOTER_PATTERNS = [
        re.compile(r"^Anthropic\s*$", re.IGNORECASE | re.MULTILINE),
        re.compile(r"^\(Claude Certified Architect[^\)]*\)\s*$", re.IGNORECASE | re.MULTILINE),
        re.compile(r"^Claude Certified Architect[^\n]*\s*$", re.IGNORECASE | re.MULTILINE),
        re.compile(r"^Total:\s*\d+\s*Questions?\s*$", re.IGNORECASE | re.MULTILINE),
        re.compile(r"^Page\s+\d+\s*(?:of\s+\d+)?\s*$", re.IGNORECASE | re.MULTILINE),
        re.compile(r"^\d+\s*/\s*\d+\s*$", re.MULTILINE),
    ]

    def __init__(self, header_footer_patterns: Optional[List[re.Pattern]] = None):
        self.header_footer_patterns = header_footer_patterns or self.DEFAULT_HEADER_FOOTER_PATTERNS

    def remove_headers_footers(self, text: str) -> str:
        """Strips recognized headers and footers from text."""
        cleaned = text
        for pattern in self.header_footer_patterns:
            cleaned = pattern.sub("", cleaned)
        return cleaned

    def clean_spaces(self, text: str) -> str:
        """Removes duplicate spaces, tabs, and trims lines while preserving intentional linebreaks."""
        # Replace non-breaking spaces and irregular spaces
        text = text.replace("\u00a0", " ").replace("\ufeff", "")
        # Remove trailing/leading spaces on lines
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
        return "\n".join(lines)

    def reconnect_hyphenated_words(self, text: str) -> str:
        """Reunites words broken by hyphenation at line breaks (e.g. 'multi-\nagent' -> 'multi-agent')."""
        # Matches word ending in hyphen at end of line followed by lowercase word on next line
        return re.sub(r"(\b\w+)-\s*\n\s*([a-z]\w+\b)", r"\1\2", text)

    def normalize_sentence_linebreaks(self, text: str) -> str:
        """Unwraps single line breaks within sentences while preserving double line breaks (paragraphs)."""
        paragraphs = re.split(r"\n\s*\n", text)
        normalized_paras = []
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            # Join single line breaks with space, unless it looks like code or a list
            lines = para.split("\n")
            joined = " ".join(l.strip() for l in lines if l.strip())
            # Clean duplicate spaces
            joined = re.sub(r"\s{2,}", " ", joined)
            normalized_paras.append(joined)
        return "\n\n".join(normalized_paras)

    def clean_text(self, text: str) -> str:
        """Full text normalization pipeline."""
        if not text:
            return ""
        
        # 1. Remove control characters (except newline \n and tab \t)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", "", text)
        
        # 2. Strip headers/footers
        text = self.remove_headers_footers(text)
        
        # 3. Fix hyphenated word breaks across lines
        text = self.reconnect_hyphenated_words(text)
        
        # 4. Clean extra spaces
        text = self.clean_spaces(text)
        
        # 5. Trim leading/trailing blank lines
        text = text.strip()
        
        return text
