"""Base abstraction for document and page extraction."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Union
import io


@dataclass
class TextBlock:
    """A geometric block of text extracted from a page."""
    text: str
    bbox: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)  # x0, y0, x1, y1
    block_type: int = 0  # 0: text, 1: image


@dataclass
class PageData:
    """Represents a single document page with its extracted text and metadata."""
    page_number: int
    text: str
    blocks: List[TextBlock] = field(default_factory=list)
    char_count: int = 0
    is_ocr: bool = False


class BaseDocumentExtractor(ABC):
    """Abstract base class for document text extractors."""

    @abstractmethod
    def extract_pages(self, source: Union[str, bytes, io.BytesIO]) -> List[PageData]:
        """Extract text and blocks from all pages of the document."""
        pass
