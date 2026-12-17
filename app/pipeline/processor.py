"""Central pipeline processor orchestrating extraction, parsing, validation, and export."""
import io
import logging
from pathlib import Path
from typing import Union, List, Optional, Callable, Dict, Any

from app.core.config import config
from app.core.models import ExtractedQuestion, ExtractionReport
from app.extractors.pdf_extractor import PdfExtractor
from app.extractors.ocr_extractor import BaseOcrEngine
from app.parsers.continuation_detector import DocumentParser
from app.validators.question_validator import QuestionValidator
from app.exporters.excel_exporter import ExcelExporter
from app.exporters.report_exporter import ReportExporter

logger = logging.getLogger(__name__)


class PdfQuestionProcessor:
    """End-to-end processor for transforming question PDFs into Excel spreadsheets and audit reports."""

    def __init__(
        self,
        extractor: Optional[PdfExtractor] = None,
        parser: Optional[DocumentParser] = None,
        validator: Optional[QuestionValidator] = None,
        excel_exporter: Optional[ExcelExporter] = None,
        report_exporter: Optional[ReportExporter] = None,
        ocr_engine: Optional[BaseOcrEngine] = None,
    ):
        self.extractor = extractor or PdfExtractor(ocr_engine=ocr_engine)
        self.parser = parser or DocumentParser()
        self.validator = validator or QuestionValidator()
        self.excel_exporter = excel_exporter or ExcelExporter()
        self.report_exporter = report_exporter or ReportExporter()

    def process(
        self,
        source: Union[str, Path, bytes, io.BytesIO],
        filename: str = "document.pdf",
        output_excel_path: Optional[Union[str, Path]] = None,
        output_report_path: Optional[Union[str, Path]] = None,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
    ) -> Dict[str, Any]:
        """Processes a PDF document from start to finish.
        
        Args:
            source: File path, bytes, or BytesIO buffer containing the PDF.
            filename: Display filename.
            output_excel_path: Optional path to write the .xlsx file.
            output_report_path: Optional path (without ext or with .md/.json) to write reports.
            progress_callback: Optional callback func(current_step, total_steps, message).
            
        Returns:
            Dict with 'questions', 'report', 'excel_bytes' (if no output path), and stats.
        """
        if progress_callback:
            progress_callback(1, 5, f"Lendo páginas do PDF: {filename}...")

        # 1. Extract raw pages and blocks
        pages = self.extractor.extract_pages(source)
        total_pages = len(pages)
        ocr_pages = [p.page_number for p in pages if p.is_ocr]

        if progress_callback:
            progress_callback(2, 5, f"Identificando questões e alternativas em {total_pages} páginas...")

        # 2. Parse questions with cross-page continuation
        raw_questions = self.parser.parse_pages(pages)

        if progress_callback:
            progress_callback(3, 5, f"Validando integridade e calculando confiança de {len(raw_questions)} questões...")

        # 3. Validate and calculate confidence scores
        validated_questions = self.validator.validate_all(raw_questions)

        # 4. Generate Audit Report
        exported_count = sum(1 for q in validated_questions if q.is_valid)
        problematic_count = len(validated_questions) - exported_count

        no_answer = [q.number for q in validated_questions if not q.correct_answers and q.number is not None]
        invalid_answer = [
            q.number for q in validated_questions 
            if any("non-existent option" in issue for issue in q.issues) and q.number is not None
        ]
        too_many_options = [q.number for q in validated_questions if len(q.options) > config.MAX_OPTIONS and q.number is not None]
        insufficient_options = [q.number for q in validated_questions if len(q.options) < config.MIN_OPTIONS and q.number is not None]
        spanning_pages = [q.number for q in validated_questions if q.spans_pages and q.number is not None]
        low_confidence = [q.number for q in validated_questions if q.confidence < 0.8 and q.number is not None]

        report = ExtractionReport(
            filename=filename,
            total_pages=total_pages,
            total_questions_detected=len(validated_questions),
            total_questions_exported=len(validated_questions),  # All extracted questions are written to Excel
            total_questions_problematic=problematic_count,
            questions_without_answer=no_answer,
            questions_with_invalid_answer=invalid_answer,
            questions_with_too_many_options=too_many_options,
            questions_with_insufficient_options=insufficient_options,
            questions_spanning_pages=spanning_pages,
            low_confidence_questions=low_confidence,
            ocr_pages_used=ocr_pages,
            details=[q.to_dict() for q in validated_questions]
        )

        if progress_callback:
            progress_callback(4, 5, "Gerando arquivo Excel (.xlsx)...")

        # 5. Export to Excel
        excel_buffer = io.BytesIO()
        self.excel_exporter.export(validated_questions, excel_buffer)
        excel_bytes = excel_buffer.getvalue()

        if output_excel_path:
            out_p = Path(output_excel_path)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_bytes(excel_bytes)
            logger.info(f"Excel file saved to: {out_p}")

        # 6. Export Reports if destination requested
        if output_report_path:
            rep_p = Path(output_report_path)
            if rep_p.suffix.lower() == ".json":
                self.report_exporter.export_json(report, rep_p)
            elif rep_p.suffix.lower() == ".md":
                self.report_exporter.export_markdown(report, rep_p)
            else:
                self.report_exporter.export_markdown(report, rep_p.with_suffix(".md"))
                self.report_exporter.export_json(report, rep_p.with_suffix(".json"))

        if progress_callback:
            progress_callback(5, 5, "Processamento concluído com sucesso!")

        return {
            "questions": validated_questions,
            "report": report,
            "excel_bytes": excel_bytes,
            "total_detected": len(validated_questions),
            "total_exported": len(validated_questions),
            "total_problematic": problematic_count,
        }
