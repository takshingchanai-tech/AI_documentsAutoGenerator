from pydantic import BaseModel, field_validator
from typing import Literal, Optional, List, Union


class ParsedRequest(BaseModel):
    doc_type: Literal["pdf", "docx", "xlsx", "csv"]
    topic: str
    languages: List[str]
    page_count: int = 5
    is_tabular: bool = False
    filename_prefix: str

    @field_validator("languages", mode="before")
    @classmethod
    def ensure_languages_list(cls, v):
        if isinstance(v, str):
            return [v]
        return v or ["English"]

    @field_validator("page_count", mode="before")
    @classmethod
    def clamp_pages(cls, v):
        try:
            return max(1, min(int(v), 50))
        except (TypeError, ValueError):
            return 5

    @field_validator("filename_prefix", mode="before")
    @classmethod
    def sanitize_prefix(cls, v):
        import re
        return re.sub(r"[^a-zA-Z0-9_]", "_", str(v or "document").lower())[:40]


class ContentBlock(BaseModel):
    type: Literal["title", "heading", "subheading", "body", "bullet_list"]
    text: Optional[str] = None
    items: Optional[List[str]] = None


class TextDocContent(BaseModel):
    language: str
    title: str
    sections: List[ContentBlock]


class Sheet(BaseModel):
    name: str
    headers: List[str]
    rows: List[List[Union[str, int, float, None]]]

    @field_validator("name", mode="before")
    @classmethod
    def truncate_sheet_name(cls, v):
        # Excel sheet names max 31 chars, no special chars
        import re
        name = re.sub(r'[/\\?*\[\]:]', '', str(v))
        return name[:31]


class TabularDocContent(BaseModel):
    language: str
    title: str
    sheets: List[Sheet]
