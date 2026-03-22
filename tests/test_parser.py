"""Tests for request parsing and schema validation."""
import pytest
from pydantic import ValidationError

from models.schemas import (
    ContentBlock,
    ParsedRequest,
    Sheet,
    TabularDocContent,
    TextDocContent,
)


class TestParsedRequest:
    def test_valid_request(self):
        req = ParsedRequest(
            doc_type="pdf",
            topic="Hong Kong AI Laws",
            languages=["English", "Traditional Chinese"],
            page_count=15,
            is_tabular=False,
            filename_prefix="hk_ai_laws",
        )
        assert req.doc_type == "pdf"
        assert len(req.languages) == 2
        assert req.page_count == 15

    def test_string_language_coerced_to_list(self):
        req = ParsedRequest(
            doc_type="docx",
            topic="Test",
            languages="French",
            filename_prefix="test",
        )
        assert req.languages == ["French"]

    def test_default_languages_when_empty(self):
        req = ParsedRequest(
            doc_type="pdf",
            topic="Test",
            languages=[],
            filename_prefix="test",
        )
        assert req.languages == ["English"]

    def test_page_count_clamped_to_50(self):
        req = ParsedRequest(
            doc_type="pdf", topic="t", languages=["English"], page_count=100, filename_prefix="t"
        )
        assert req.page_count == 50

    def test_page_count_minimum_1(self):
        req = ParsedRequest(
            doc_type="pdf", topic="t", languages=["English"], page_count=0, filename_prefix="t"
        )
        assert req.page_count == 1

    def test_filename_prefix_sanitized(self):
        req = ParsedRequest(
            doc_type="csv",
            topic="t",
            languages=["English"],
            filename_prefix="Hong Kong AI Laws!!! @#$",
        )
        assert " " not in req.filename_prefix
        assert "!" not in req.filename_prefix
        assert "@" not in req.filename_prefix

    def test_invalid_doc_type_raises(self):
        with pytest.raises(ValidationError):
            ParsedRequest(
                doc_type="pptx",  # not supported
                topic="t",
                languages=["English"],
                filename_prefix="t",
            )

    def test_all_doc_types_valid(self):
        for dt in ["pdf", "docx", "xlsx", "csv"]:
            req = ParsedRequest(doc_type=dt, topic="t", languages=["English"], filename_prefix="t")
            assert req.doc_type == dt


class TestTextDocContent:
    def test_valid_content(self):
        content = TextDocContent(
            language="English",
            title="Test Doc",
            sections=[
                ContentBlock(type="heading", text="Chapter 1"),
                ContentBlock(type="body", text="Body text here."),
                ContentBlock(type="bullet_list", items=["A", "B", "C"]),
            ],
        )
        assert len(content.sections) == 3

    def test_empty_sections_allowed(self):
        content = TextDocContent(language="English", title="Empty", sections=[])
        assert content.sections == []

    def test_invalid_block_type_raises(self):
        with pytest.raises(ValidationError):
            ContentBlock(type="unknown_type", text="hello")

    def test_all_block_types_valid(self):
        for bt in ["title", "heading", "subheading", "body", "bullet_list"]:
            block = ContentBlock(type=bt, text="text")
            assert block.type == bt


class TestTabularDocContent:
    def test_valid_tabular(self):
        content = TabularDocContent(
            language="English",
            title="Sales",
            sheets=[
                Sheet(
                    name="Q1",
                    headers=["Month", "Revenue"],
                    rows=[["Jan", 1000], ["Feb", 2000]],
                )
            ],
        )
        assert len(content.sheets) == 1
        assert content.sheets[0].name == "Q1"

    def test_sheet_name_truncated_to_31_chars(self):
        sheet = Sheet(
            name="This is a very long sheet name that exceeds Excel limit",
            headers=["A"],
            rows=[],
        )
        assert len(sheet.name) <= 31

    def test_sheet_name_special_chars_removed(self):
        sheet = Sheet(name="Sales / Data [Q1]", headers=["A"], rows=[])
        assert "/" not in sheet.name
        assert "[" not in sheet.name
        assert "]" not in sheet.name

    def test_rows_with_mixed_types(self):
        sheet = Sheet(
            name="Mixed",
            headers=["Name", "Count", "Rate", "Active"],
            rows=[["Alice", 42, 3.14, None], ["Bob", 0, 0.0, "yes"]],
        )
        assert sheet.rows[0][2] == 3.14
        assert sheet.rows[0][3] is None

    def test_empty_sheets_allowed(self):
        content = TabularDocContent(language="English", title="Empty", sheets=[])
        assert content.sheets == []


class TestLLMClientJsonParsing:
    """Test the JSON extraction logic without making actual API calls."""

    def _make_client(self):
        from models.llm_client import LLMClient
        # Use a dummy key — we only test _parse_json, no API calls made
        return LLMClient(model_name="gpt-4o", api_key="test-key", provider="openai")

    def test_plain_json(self):
        client = self._make_client()
        result = client._parse_json('{"key": "value", "num": 42}')
        assert result == {"key": "value", "num": 42}

    def test_json_with_code_fence(self):
        client = self._make_client()
        result = client._parse_json('```json\n{"key": "value"}\n```')
        assert result == {"key": "value"}

    def test_json_with_preamble(self):
        client = self._make_client()
        result = client._parse_json('Here is the JSON:\n{"key": "value"}')
        assert result == {"key": "value"}

    def test_nested_json(self):
        client = self._make_client()
        raw = '{"title": "test", "sections": [{"type": "heading", "text": "hello"}]}'
        result = client._parse_json(raw)
        assert result["sections"][0]["text"] == "hello"

    def test_invalid_json_raises(self):
        client = self._make_client()
        with pytest.raises(ValueError):
            client._parse_json("no json here at all")

    def test_no_json_raises(self):
        client = self._make_client()
        with pytest.raises(ValueError):
            client._parse_json("just some plain text with no braces")
