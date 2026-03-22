import json
import re
import time
from typing import List, Dict, Optional

from openai import OpenAI, RateLimitError, APIError

from config import QWEN_BASE_URL
from models.schemas import ParsedRequest, TextDocContent, TabularDocContent


class LLMClient:
    def __init__(self, model_name: str, api_key: str, provider: str):
        self.model_name = model_name
        self.provider = provider
        base_url = QWEN_BASE_URL if provider == "qwen" else None
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def chat(self, messages: List[Dict], max_tokens: int = 1024) -> str:
        return self._call(messages, max_tokens)

    def parse_request(self, user_text: str) -> Optional[ParsedRequest]:
        """Detect if user_text is a document request and extract parameters."""
        prompt = f"""You are a document request parser.

Analyze this user request: "{user_text}"

If it is a request to generate a document (PDF, Word, Excel, CSV, spreadsheet, report, etc.):
Return ONLY a JSON object with these exact fields:
{{
  "doc_type": "pdf" | "docx" | "xlsx" | "csv",
  "topic": "what the document is about",
  "languages": ["Language1", "Language2"],
  "page_count": <integer, number of pages requested, default 5>,
  "is_tabular": <true if spreadsheet/table data, false for text/prose>,
  "filename_prefix": "short_snake_case_name"
}}

If it is NOT a document request (e.g., greetings, questions, general chat):
Return ONLY: {{"is_document_request": false}}

Rules:
- "Traditional Chinese" for Hong Kong/Taiwan, "Simplified Chinese" for mainland China
- If user says "Chinese" without context, use "Traditional Chinese"
- For xlsx/csv always set is_tabular=true
- filename_prefix: max 30 chars, snake_case, no special chars
- Return ONLY valid JSON, no explanation, no code fences"""

        try:
            response = self._call([{"role": "user", "content": prompt}], max_tokens=400)
            data = self._parse_json(response)

            if not data.get("is_document_request", True):
                return None
            if "doc_type" not in data:
                return None

            return ParsedRequest(**data)
        except Exception:
            return None

    def generate_text_content(
        self, topic: str, language: str, page_count: int
    ) -> TextDocContent:
        """Generate structured text document content."""
        word_target = page_count * 300
        section_count = max(8, page_count)

        system = (
            "You are a professional document writer and subject matter expert. "
            "Generate comprehensive, accurate, well-researched content. "
            "Return ONLY valid JSON with no markdown code fences or explanation."
        )

        user = f"""Write a professional document about: "{topic}"
Language: {language} (write ALL content in {language})
Target: ~{word_target} words ({page_count} pages), at least {section_count} major sections.

Return ONLY this JSON structure:
{{
  "language": "{language}",
  "title": "Document title in {language}",
  "sections": [
    {{"type": "heading", "text": "Section title"}},
    {{"type": "body", "text": "Detailed paragraph with 200-400 words..."}},
    {{"type": "subheading", "text": "Subsection title"}},
    {{"type": "body", "text": "More detailed content..."}},
    {{"type": "bullet_list", "items": ["item 1", "item 2", "item 3"]}}
  ]
}}

Requirements:
- ALL text must be in {language}
- Body sections: 200-400 words each, covering specific practical details
- Include real facts, laws, regulations, requirements — no generic filler
- Use headings → subheadings → body → bullet_list structure
- No markdown syntax inside text/items fields (plain text only)"""

        response = self._call(
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            max_tokens=8000,
        )
        data = self._parse_json(response)
        return TextDocContent(**data)

    def generate_tabular_content(
        self, topic: str, language: str, row_count: int
    ) -> TabularDocContent:
        """Generate structured tabular content for Excel/CSV."""
        system = (
            "You are a data analyst and professional spreadsheet designer. "
            "Generate comprehensive, realistic, well-structured tabular data. "
            "Return ONLY valid JSON with no markdown code fences or explanation."
        )

        user = f"""Create a spreadsheet about: "{topic}"
Language: {language} (use {language} for all text)
Target: ~{row_count} rows of meaningful data.

Return ONLY this JSON structure:
{{
  "language": "{language}",
  "title": "Spreadsheet title",
  "sheets": [
    {{
      "name": "Sheet Name (max 31 chars)",
      "headers": ["Column 1", "Column 2", "Column 3"],
      "rows": [
        ["value1", "value2", 123],
        ["value4", "value5", 456]
      ]
    }}
  ]
}}

Requirements:
- Multiple sheets if logical (e.g., Summary + Details + By Category)
- Headers descriptive and in {language}
- Numbers as raw numbers (not strings), empty cells as null
- Sheet names max 31 chars, no special characters / \\ ? * [ ] :
- Realistic, useful data — not placeholder text"""

        response = self._call(
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            max_tokens=6000,
        )
        data = self._parse_json(response)
        return TabularDocContent(**data)

    def _call(self, messages: List[Dict], max_tokens: int) -> str:
        """Call the LLM with retry on rate limit."""
        for attempt in range(3):
            try:
                resp = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    max_tokens=max_tokens,
                )
                return resp.choices[0].message.content or ""
            except RateLimitError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
            except APIError as e:
                if attempt == 2:
                    raise
                time.sleep(1)
        return ""

    def _parse_json(self, text: str) -> dict:
        """Extract and parse JSON from LLM response."""
        # Strip markdown code fences
        text = re.sub(r"```(?:json)?\s*", "", text)
        text = re.sub(r"```\s*", "", text)
        text = text.strip()

        # Find the start of the JSON object
        start = text.find("{")
        if start == -1:
            raise ValueError(f"No JSON object found in response: {text[:200]}")

        # Use JSONDecoder to find the exact end of the object
        decoder = json.JSONDecoder()
        try:
            obj, _ = decoder.raw_decode(text, start)
            return obj
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in response: {e}\nResponse: {text[:300]}")
