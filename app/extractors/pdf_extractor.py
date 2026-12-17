"""PDF Document text extractor with spatial block sorting and OCR fallback."""
import io
import logging
from typing import List, Optional, Union
from app.core.config import config
from app.extractors.base import BaseDocumentExtractor, PageData, TextBlock
from app.extractors.ocr_extractor import BaseOcrEngine

logger = logging.getLogger(__name__)


class PdfExtractor(BaseDocumentExtractor):
    """Robust PDF text extractor utilizing PyMuPDF (fitz) with fallback to pypdf,
    spatial block reordering, and OCR fallback for scanned pages.
    """

    def __init__(self, ocr_engine: Optional[BaseOcrEngine] = None):
        self.ocr_engine = ocr_engine
        self._fitz_available = False
        try:
            import pymupdf as fitz  # PyMuPDF modern import
            self._fitz = fitz
            self._fitz_available = True
        except ImportError:
            try:
                import fitz
                self._fitz = fitz
                self._fitz_available = True
            except ImportError:
                self._fitz = None
                logger.info("PyMuPDF not found; will fallback to pypdf.")

    def extract_pages(self, source: Union[str, bytes, io.BytesIO]) -> List[PageData]:
        if self._fitz_available:
            try:
                return self._extract_with_fitz(source)
            except Exception as e:
                logger.warning(f"PyMuPDF extraction failed: {e}. Falling back to pypdf.")
                return self._extract_with_pypdf(source)
        else:
            return self._extract_with_pypdf(source)

    def _extract_with_fitz(self, source: Union[str, bytes, io.BytesIO]) -> List[PageData]:
        pages_data: List[PageData] = []
        
        if isinstance(source, str):
            doc = self._fitz.open(source)
        elif isinstance(source, bytes):
            doc = self._fitz.open(stream=source, filetype="pdf")
        elif isinstance(source, io.BytesIO):
            doc = self._fitz.open(stream=source.getvalue(), filetype="pdf")
        else:
            raise ValueError(f"Unsupported PDF source type: {type(source)}")

        try:
            for page_idx in range(len(doc)):
                page = doc[page_idx]
                page_num = page_idx + 1

                # Extract geometric text blocks
                # format: (x0, y0, x1, y1, text, block_no, block_type)
                raw_blocks = page.get_text("blocks")
                
                # Filter text blocks and sort by vertical position (y0), then horizontal (x0)
                text_blocks: List[TextBlock] = []
                for b in raw_blocks:
                    if len(b) >= 7 and b[6] == 0:  # text block
                        text_content = b[4].strip()
                        if text_content:
                            text_blocks.append(TextBlock(
                                text=b[4],
                                bbox=(b[0], b[1], b[2], b[3]),
                                block_type=b[6]
                            ))

                # Sort blocks top-to-bottom:
                # To avoid jitter when items are on the same line, group by close y coordinates (~5 pts)
                text_blocks.sort(key=lambda blk: (round(blk.bbox[1] / 5.0) * 5.0, blk.bbox[0]))

                combined_text = "\n\n".join(blk.text.strip() for blk in text_blocks if blk.text.strip())
                char_count = len(combined_text.strip())
                is_ocr = False

                # Fallback to OCR if character density is too low (scanned document)
                if char_count < config.OCR_MIN_CHARS_PER_PAGE and self.ocr_engine is not None:
                    pix = page.get_pixmap()
                    img_bytes = pix.tobytes("png")
                    ocr_text = self.ocr_engine.extract_text_from_image(img_bytes)
                    if ocr_text and len(ocr_text.strip()) > char_count:
                        combined_text = ocr_text.strip()
                        char_count = len(combined_text)
                        is_ocr = True
                        text_blocks = [TextBlock(text=combined_text)]

                pages_data.append(PageData(
                    page_number=page_num,
                    text=combined_text,
                    blocks=text_blocks,
                    char_count=char_count,
                    is_ocr=is_ocr
                ))
        finally:
            doc.close()

        return pages_data

    def _extract_with_pypdf(self, source: Union[str, bytes, io.BytesIO]) -> List[PageData]:
        from pypdf import PdfReader
        
        pages_data: List[PageData] = []
        if isinstance(source, (bytes, io.BytesIO)):
            stream = io.BytesIO(source) if isinstance(source, bytes) else source
            reader = PdfReader(stream)
        else:
            reader = PdfReader(source)

        for page_idx, page in enumerate(reader.pages):
            page_num = page_idx + 1
            extracted_text = page.extract_text() or ""
            pages_data.append(PageData(
                page_number=page_num,
                text=extracted_text.strip(),
                blocks=[TextBlock(text=extracted_text)],
                char_count=len(extracted_text.strip()),
                is_ocr=False
            ))

        return pages_data
