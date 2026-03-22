"""Tests for all document generators."""
import pytest
from pathlib import Path
import tempfile

from models.schemas import ContentBlock, Sheet, TabularDocContent, TextDocContent
from generators.pdf_generator import PDFGenerator
from generators.word_generator import WordGenerator
from generators.excel_generator import ExcelGenerator
from generators.csv_generator import CSVGenerator


@pytest.fixture
def tmp_dir():
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@pytest.fixture
def text_content_english():
    return TextDocContent(
        language="English",
        title="Hong Kong AI Company Laws",
        sections=[
            ContentBlock(type="heading", text="1. Introduction"),
            ContentBlock(
                type="body",
                text="Hong Kong has established a comprehensive regulatory framework for AI companies.",
            ),
            ContentBlock(type="subheading", text="1.1 Overview"),
            ContentBlock(type="body", text="Companies must comply with various ordinances."),
            ContentBlock(
                type="bullet_list",
                items=["Companies Ordinance", "Personal Data (Privacy) Ordinance", "Cybersecurity Law"],
            ),
            ContentBlock(type="heading", text="2. Registration Requirements"),
            ContentBlock(type="body", text="All AI companies must register with the Companies Registry."),
        ],
    )


@pytest.fixture
def text_content_chinese():
    return TextDocContent(
        language="Traditional Chinese",
        title="香港人工智能公司法律指南",
        sections=[
            ContentBlock(type="heading", text="第一章：監管框架"),
            ContentBlock(type="body", text="香港為人工智能公司建立了全面的監管框架。"),
            ContentBlock(type="bullet_list", items=["公司條例", "個人資料（私隱）條例", "網絡安全法"]),
        ],
    )


@pytest.fixture
def tabular_content():
    return TabularDocContent(
        language="English",
        title="Q1 2026 Sales Report",
        sheets=[
            Sheet(
                name="January",
                headers=["Product", "Units Sold", "Revenue (USD)", "Region"],
                rows=[
                    ["Widget Pro", 1240, 62000.00, "APAC"],
                    ["Widget Lite", 3200, 48000.00, "EMEA"],
                    [None, 0, 0, "Americas"],
                ],
            ),
            Sheet(
                name="Summary",
                headers=["Month", "Total Units", "Total Revenue"],
                rows=[
                    ["January", 4440, 110000],
                    ["February", 3910, 98500],
                ],
            ),
        ],
    )


class TestPDFGenerator:
    def test_english_text_doc(self, tmp_dir, text_content_english):
        gen = PDFGenerator()
        out = tmp_dir / "test_en.pdf"
        result = gen.generate(text_content_english, out)
        assert result == out
        assert out.exists()
        assert out.stat().st_size > 500  # Non-empty PDF

    def test_chinese_text_doc(self, tmp_dir, text_content_chinese):
        gen = PDFGenerator()
        out = tmp_dir / "test_zh.pdf"
        result = gen.generate(text_content_chinese, out)
        assert result == out
        assert out.exists()
        assert out.stat().st_size > 500

    def test_tabular_content(self, tmp_dir, tabular_content):
        gen = PDFGenerator()
        out = tmp_dir / "test_table.pdf"
        result = gen.generate(tabular_content, out)
        assert result == out
        assert out.exists()
        assert out.stat().st_size > 500

    def test_empty_sections(self, tmp_dir):
        content = TextDocContent(language="English", title="Empty Doc", sections=[])
        gen = PDFGenerator()
        out = tmp_dir / "test_empty.pdf"
        result = gen.generate(content, out)
        assert out.exists()

    def test_content_with_newlines_in_body(self, tmp_dir):
        content = TextDocContent(
            language="English",
            title="Multi-Para Doc",
            sections=[
                ContentBlock(
                    type="body",
                    text="First paragraph.\n\nSecond paragraph.\n\nThird paragraph.",
                )
            ],
        )
        gen = PDFGenerator()
        out = tmp_dir / "test_paras.pdf"
        gen.generate(content, out)
        assert out.exists()


class TestWordGenerator:
    def test_english_text_doc(self, tmp_dir, text_content_english):
        gen = WordGenerator()
        out = tmp_dir / "test_en.docx"
        result = gen.generate(text_content_english, out)
        assert result == out
        assert out.exists()
        assert out.stat().st_size > 1000

    def test_chinese_text_doc(self, tmp_dir, text_content_chinese):
        gen = WordGenerator()
        out = tmp_dir / "test_zh.docx"
        result = gen.generate(text_content_chinese, out)
        assert result == out
        assert out.exists()

    def test_tabular_content(self, tmp_dir, tabular_content):
        gen = WordGenerator()
        out = tmp_dir / "test_table.docx"
        result = gen.generate(tabular_content, out)
        assert result == out
        assert out.exists()
        assert out.stat().st_size > 5000

    def test_valid_docx_structure(self, tmp_dir, text_content_english):
        from docx import Document
        gen = WordGenerator()
        out = tmp_dir / "test_structure.docx"
        gen.generate(text_content_english, out)
        doc = Document(str(out))
        # Should have paragraphs
        assert len(doc.paragraphs) > 0


class TestExcelGenerator:
    def test_tabular_content(self, tmp_dir, tabular_content):
        gen = ExcelGenerator()
        out = tmp_dir / "test.xlsx"
        result = gen.generate(tabular_content, out)
        assert result == out
        assert out.exists()
        assert out.stat().st_size > 1000

    def test_multiple_sheets(self, tmp_dir, tabular_content):
        from openpyxl import load_workbook
        gen = ExcelGenerator()
        out = tmp_dir / "test_multi.xlsx"
        gen.generate(tabular_content, out)
        wb = load_workbook(str(out))
        assert len(wb.sheetnames) == 2
        assert "January" in wb.sheetnames
        assert "Summary" in wb.sheetnames

    def test_header_row_content(self, tmp_dir, tabular_content):
        from openpyxl import load_workbook
        gen = ExcelGenerator()
        out = tmp_dir / "test_headers.xlsx"
        gen.generate(tabular_content, out)
        wb = load_workbook(str(out))
        ws = wb["January"]
        # First row should be the headers
        assert ws.cell(1, 1).value == "Product"
        assert ws.cell(1, 2).value == "Units Sold"

    def test_text_content_as_sheet(self, tmp_dir, text_content_english):
        from openpyxl import load_workbook
        gen = ExcelGenerator()
        out = tmp_dir / "test_text.xlsx"
        gen.generate(text_content_english, out)
        wb = load_workbook(str(out))
        assert "Content" in wb.sheetnames

    def test_null_cells_handled(self, tmp_dir):
        content = TabularDocContent(
            language="English",
            title="Null Test",
            sheets=[
                Sheet(
                    name="Data",
                    headers=["A", "B", "C"],
                    rows=[[None, "value", None], ["x", None, 42]],
                )
            ],
        )
        gen = ExcelGenerator()
        out = tmp_dir / "test_nulls.xlsx"
        gen.generate(content, out)
        assert out.exists()


class TestCSVGenerator:
    def test_tabular_content(self, tmp_dir, tabular_content):
        gen = CSVGenerator()
        out = tmp_dir / "test.csv"
        result = gen.generate(tabular_content, out)
        assert result == out
        assert out.exists()

    def test_csv_has_header_row(self, tmp_dir, tabular_content):
        import csv
        gen = CSVGenerator()
        out = tmp_dir / "test_header.csv"
        gen.generate(tabular_content, out)
        with open(out, encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            rows = list(reader)
        assert rows[0] == ["Product", "Units Sold", "Revenue (USD)", "Region"]
        assert len(rows) > 1

    def test_uses_first_sheet_only(self, tmp_dir, tabular_content):
        import csv
        gen = CSVGenerator()
        out = tmp_dir / "test_first_sheet.csv"
        gen.generate(tabular_content, out)
        with open(out, encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            rows = list(reader)
        # January sheet has 4 columns, Summary has 3 — verify we got January
        assert rows[0] == ["Product", "Units Sold", "Revenue (USD)", "Region"]

    def test_utf8_bom_encoding(self, tmp_dir, tabular_content):
        gen = CSVGenerator()
        out = tmp_dir / "test_encoding.csv"
        gen.generate(tabular_content, out)
        raw = out.read_bytes()
        assert raw[:3] == b"\xef\xbb\xbf"  # UTF-8 BOM for Excel compatibility

    def test_text_content_as_csv(self, tmp_dir, text_content_english):
        import csv
        gen = CSVGenerator()
        out = tmp_dir / "test_text.csv"
        gen.generate(text_content_english, out)
        with open(out, encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            rows = list(reader)
        assert rows[0] == ["Section", "Content"]
        assert len(rows) > 1
