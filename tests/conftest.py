"""Pytest fixtures and configuration."""
import pytest
from app.parsers.normalizer import TextNormalizer
from app.parsers.question_detector import QuestionDetector
from app.parsers.option_detector import OptionDetector
from app.parsers.answer_detector import AnswerDetector
from app.parsers.continuation_detector import DocumentParser
from app.validators.question_validator import QuestionValidator
from app.exporters.excel_exporter import ExcelExporter
from app.exporters.report_exporter import ReportExporter
from app.pipeline.processor import PdfQuestionProcessor


@pytest.fixture
def normalizer():
    return TextNormalizer()


@pytest.fixture
def question_detector():
    return QuestionDetector()


@pytest.fixture
def option_detector():
    return OptionDetector()


@pytest.fixture
def answer_detector():
    return AnswerDetector()


@pytest.fixture
def document_parser():
    return DocumentParser()


@pytest.fixture
def question_validator():
    return QuestionValidator()


@pytest.fixture
def excel_exporter():
    return ExcelExporter()


@pytest.fixture
def report_exporter():
    return ReportExporter()


@pytest.fixture
def processor():
    return PdfQuestionProcessor()
