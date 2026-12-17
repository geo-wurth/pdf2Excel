"""OCR abstraction and pluggable OCR engines."""
from abc import ABC, abstractmethod
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class BaseOcrEngine(ABC):
    """Abstract interface for OCR engines."""

    @abstractmethod
    def extract_text_from_image(self, image_bytes: bytes) -> str:
        """Extract text from an image represented by raw bytes."""
        pass


class TesseractOcrEngine(BaseOcrEngine):
    """Tesseract OCR engine implementation with graceful fallback."""

    def __init__(self, tesseract_cmd: Optional[str] = None):
        self.tesseract_cmd = tesseract_cmd
        self._available = False
        try:
            import pytesseract
            if self.tesseract_cmd:
                pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd
            self._pytesseract = pytesseract
            self._available = True
        except ImportError:
            logger.warning("pytesseract is not installed. OCR fallback will be disabled.")
            self._pytesseract = None

    def extract_text_from_image(self, image_bytes: bytes) -> str:
        if not self._available or not self._pytesseract:
            logger.warning("Tesseract OCR requested but not available.")
            return ""
        try:
            import io
            from PIL import Image
            image = Image.open(io.BytesIO(image_bytes))
            return self._pytesseract.image_to_string(image)
        except Exception as e:
            logger.error(f"Error during Tesseract OCR extraction: {e}")
            return ""


class MockOcrEngine(BaseOcrEngine):
    """Mock OCR engine for testing purposes."""

    def __init__(self, mock_text: str = ""):
        self.mock_text = mock_text

    def extract_text_from_image(self, image_bytes: bytes) -> str:
        return self.mock_text
