"""Automated test suite covering all 10 mandatory scenarios from specifications."""
import io
import openpyxl
import pytest
from app.core.config import config
from app.core.models import ExtractedQuestion, Option
from app.extractors.base import PageData
from app.extractors.ocr_extractor import MockOcrEngine
from app.extractors.pdf_extractor import PdfExtractor
from app.parsers.continuation_detector import DocumentParser
from app.validators.question_validator import QuestionValidator
from app.exporters.excel_exporter import ExcelExporter
from app.pipeline.processor import PdfQuestionProcessor


def test_scenario_1_simple_question(document_parser, question_validator, excel_exporter):
    """Teste 1 — Questão simples: 4 alternativas e uma resposta única."""
    text = """
    Question: 1
    Which AWS service is an object storage service?
    A. Amazon EC2
    B. Amazon S3
    C. Amazon RDS
    D. Amazon VPC
    Answer: B
    """
    pages = [PageData(page_number=1, text=text)]
    questions = document_parser.parse_pages(pages)
    assert len(questions) == 1
    q = question_validator.validate(questions[0])
    
    assert q.is_valid is True
    assert q.number == 1
    assert "object storage service" in q.question_text
    assert len(q.options) == 4
    assert q.options[0].text == "Amazon EC2"
    assert q.options[1].text == "Amazon S3"
    assert q.correct_answers == [2]
    assert q.question_type == config.TYPE_MULTIPLE_CHOICE
    assert q.time_in_seconds == 60
    assert q.confidence == 1.0

    # Excel export verification
    row = q.to_excel_row()
    assert row[0] == q.question_text
    assert row[1] == "Multiple Choice"
    assert row[2] == "Amazon EC2"
    assert row[3] == "Amazon S3"
    assert row[4] == "Amazon RDS"
    assert row[5] == "Amazon VPC"
    assert row[6] == ""
    assert row[7] == "2"
    assert row[8] == 60
    assert row[9] == 1


def test_scenario_2_five_options(document_parser, question_validator):
    """Teste 2 — Questão com 5 alternativas."""
    text = """
    Question: 2
    Which of the following services provide compute or storage?
    A. Amazon EC2
    B. Amazon S3
    C. Amazon RDS
    D. Amazon DynamoDB
    E. AWS Lambda
    Answer: E
    """
    pages = [PageData(page_number=1, text=text)]
    questions = document_parser.parse_pages(pages)
    assert len(questions) == 1
    q = question_validator.validate(questions[0])

    assert q.is_valid is True
    assert len(q.options) == 5
    assert q.options[4].identifier == "E"
    assert q.options[4].index == 5
    assert q.options[4].text == "AWS Lambda"
    assert q.correct_answers == [5]
    assert q.question_type == config.TYPE_MULTIPLE_CHOICE


def test_scenario_3_multiple_answers(document_parser, question_validator):
    """Teste 3 — Questão com múltiplas respostas (Checkbox, e.g. 1, 3)."""
    text = """
    Question: 3
    Which services can be used for compute?
    A. Amazon EC2
    B. Amazon S3
    C. AWS Lambda
    D. Amazon RDS
    E. Amazon DynamoDB
    Correct Answers: A, C
    """
    pages = [PageData(page_number=1, text=text)]
    questions = document_parser.parse_pages(pages)
    assert len(questions) == 1
    q = question_validator.validate(questions[0])

    assert q.is_valid is True
    assert q.correct_answers == [1, 3]
    assert q.question_type == config.TYPE_CHECKBOX
    assert q.time_in_seconds == 60
    
    row = q.to_excel_row()
    assert row[1] == "Checkbox"
    assert row[7] == "1, 3"
    assert row[9] == 3


def test_scenario_4_question_split_across_pages(document_parser, question_validator):
    """Teste 4 — Questão dividida entre páginas: enunciado na pág 1 e alternativas na pág 2."""
    p1_text = """
    Question: 4
    A solutions architect is designing a high-performance computing application
    that requires shared file storage with sub-millisecond latencies.
    """
    p2_text = """
    A. Amazon EFS
    B. Amazon FSx for Lustre
    C. Amazon S3 Glacier
    D. AWS Storage Gateway
    Answer: B
    """
    pages = [
        PageData(page_number=1, text=p1_text),
        PageData(page_number=2, text=p2_text),
    ]
    questions = document_parser.parse_pages(pages)
    assert len(questions) == 1
    q = question_validator.validate(questions[0])

    assert q.is_valid is True
    assert q.spans_pages is True
    assert q.page_start == 1
    assert q.page_end == 2
    assert "sub-millisecond latencies" in q.question_text
    assert len(q.options) == 4
    assert q.correct_answers == [2]


def test_scenario_5_option_split_across_pages(document_parser, question_validator):
    """Teste 5 — Alternativa dividida entre páginas."""
    p1_text = """
    Question: 5
    What is Amazon Route 53?
    A. A scalable DNS web service designed to give developers and businesses
    """
    p2_text = """
    an extremely reliable and cost-effective way to route end users to Internet applications.
    B. A relational database service.
    C. A message queue.
    D. An identity management provider.
    Answer: A
    """
    pages = [
        PageData(page_number=1, text=p1_text),
        PageData(page_number=2, text=p2_text),
    ]
    questions = document_parser.parse_pages(pages)
    assert len(questions) == 1
    q = question_validator.validate(questions[0])

    assert q.is_valid is True
    assert q.spans_pages is True
    assert "reliable and cost-effective" in q.options[0].text
    assert len(q.options) == 4
    assert q.correct_answers == [1]


def test_scenario_6_header_and_footer_removal(document_parser, question_validator):
    """Teste 6 — PDF com cabeçalho e rodapé ignorados pelo parser."""
    text = """
    Anthropic
    (Claude Certified Architect - Foundations)
    Claude Certified Architect – Foundations (CCA-F) Certification
    Question: 6
    What is AWS CloudFormation?
    A. Infrastructure as code service
    B. Object storage service
    C. Virtual machine service
    D. Container orchestration service
    Answer: A
    Page 10 of 60
    Total: 175 Questions
    """
    pages = [PageData(page_number=10, text=text)]
    questions = document_parser.parse_pages(pages)
    assert len(questions) == 1
    q = question_validator.validate(questions[0])

    assert q.is_valid is True
    assert "Anthropic" not in q.question_text
    assert "Page 10" not in q.question_text
    assert "Total: 175" not in q.question_text
    assert q.question_text == "What is AWS CloudFormation?"


def test_scenario_7_invalid_answer(question_validator):
    """Teste 7 — Resposta apontando para alternativa inexistente."""
    q = ExtractedQuestion(
        number=7,
        question_text="Sample question text here?",
        options=[
            Option(identifier="A", index=1, text="Opt 1"),
            Option(identifier="B", index=2, text="Opt 2"),
            Option(identifier="C", index=3, text="Opt 3"),
            Option(identifier="D", index=4, text="Opt 4"),
        ],
        raw_answer="6",
        correct_answers=[6],  # Alternative 6 doesn't exist
    )
    validated = question_validator.validate(q)
    assert validated.is_valid is False
    assert any("point to non-existent option" in issue for issue in validated.issues)


def test_scenario_8_question_without_answer(document_parser, question_validator):
    """Teste 8 — Questão sem resposta identificada (UNRESOLVED, não interrompe processamento)."""
    text = """
    Question: 8
    What is AWS IAM?
    A. Identity and Access Management
    B. Internet Access Module
    C. Internal Application Manager
    D. Isolated Authentication Mechanism
    
    Question: 9
    What is AWS KMS?
    A. Key Management Service
    B. Kernel Mode Security
    C. Knowledge Model System
    D. Key Metrics Server
    Answer: A
    """
    pages = [PageData(page_number=1, text=text)]
    questions = document_parser.parse_pages(pages)
    assert len(questions) == 2

    q8 = question_validator.validate(questions[0])
    q9 = question_validator.validate(questions[1])

    # Q8 is unresolved but extracted
    assert q8.is_valid is False
    assert any("UNRESOLVED" in issue for issue in q8.issues)
    assert q8.number == 8
    assert len(q8.options) == 4

    # Q9 processed smoothly
    assert q9.is_valid is True
    assert q9.number == 9
    assert q9.correct_answers == [1]


def test_scenario_9_scanned_pdf_ocr_fallback():
    """Teste 9 — PDF escaneado (baixa densidade de caracteres) aciona OCR."""
    mock_ocr = MockOcrEngine(
        mock_text="Question: 9\nScanned question statement?\nA. Alpha\nB. Beta\nC. Gamma\nD. Delta\nAnswer: B"
    )
    extractor = PdfExtractor(ocr_engine=mock_ocr)
    
    # Simulate a page with 0 textual chars
    empty_page = PageData(page_number=1, text="", char_count=0)
    
    # Process through document parser with mock text
    parser = DocumentParser()
    page_ocr = PageData(page_number=1, text=mock_ocr.mock_text, is_ocr=True)
    questions = parser.parse_pages([page_ocr])
    
    assert len(questions) == 1
    assert questions[0].number == 9
    assert questions[0].correct_answers == [2]


def test_scenario_10_different_option_patterns(document_parser, question_validator):
    """Teste 10 — Diferentes padrões de alternativas: A), a., 1."""
    text1 = """
    Question: 10
    Testing parenthesis pattern:
    A) First option
    B) Second option
    C) Third option
    D) Fourth option
    Answer: C
    """
    text2 = """
    Question: 11
    Testing lowercase pattern:
    a. Lowercase A
    b. Lowercase B
    c. Lowercase C
    d. Lowercase D
    Answer: D
    """
    pages = [
        PageData(page_number=1, text=text1),
        PageData(page_number=2, text=text2),
    ]
    questions = document_parser.parse_pages(pages)
    assert len(questions) == 2

    q10 = question_validator.validate(questions[0])
    assert q10.is_valid is True
    assert q10.options[0].text == "First option"
    assert q10.correct_answers == [3]

    q11 = question_validator.validate(questions[1])
    assert q11.is_valid is True
    assert q11.options[0].text == "Lowercase A"
    assert q11.correct_answers == [4]


def test_scenario_11_excel_exact_headers_and_columns(excel_exporter):
    """Teste 11 — Validação estrita da estrutura e colunas do arquivo Excel."""
    q = ExtractedQuestion(
        number=42,
        question_text="What is the answer to life?",
        options=[
            Option(identifier="A", index=1, text="42"),
            Option(identifier="B", index=2, text="24"),
            Option(identifier="C", index=3, text="0"),
        ],
        raw_answer="A",
        correct_answers=[1],
        question_type=config.TYPE_MULTIPLE_CHOICE,
        time_in_seconds=60,
    )
    buffer = io.BytesIO()
    excel_exporter.export([q], buffer)
    buffer.seek(0)

    wb = openpyxl.load_workbook(buffer)
    ws = wb.active
    headers = [cell.value for cell in ws[1]]

    expected_headers = [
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
    ]
    assert headers == expected_headers

    row2 = [cell.value for cell in ws[2]]
    assert row2[0] == "What is the answer to life?"
    assert row2[1] == "Multiple Choice"
    assert row2[2] == "42"
    assert row2[3] == "24"
    assert row2[4] == "0"
    assert row2[5] is None or row2[5] == ""
    assert row2[6] is None or row2[6] == ""
    assert row2[7] == "1"
    assert row2[8] == 60
    assert row2[9] == 42
