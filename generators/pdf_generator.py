from pathlib import Path
from typing import Union

from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from generators.base import DocumentGenerator
from models.schemas import TabularDocContent, TextDocContent

# CID font definitions — built into reportlab, no font files needed.
# Requires PDF viewer with Asian font pack (Adobe Reader, macOS Preview, Chrome).
_CID_FONT_MAP = {
    "traditional chinese": ("MHei-Medium", True),
    "cantonese": ("MHei-Medium", True),
    "hong kong": ("MHei-Medium", True),
    "simplified chinese": ("STSong-Light", True),
    "mandarin": ("STSong-Light", True),
    "chinese": ("STSong-Light", True),
    "japanese": ("HeiseiMin-W3", True),
    "korean": ("HYSMyeongJo-Medium", True),
}

_registered: set = set()


def _font_for_language(language: str) -> tuple[str, bool]:
    """Return (font_name, is_cjk) for the given language string."""
    lang = language.lower()
    for key, (font_name, is_cjk) in _CID_FONT_MAP.items():
        if key in lang:
            if font_name not in _registered:
                try:
                    pdfmetrics.registerFont(UnicodeCIDFont(font_name))
                    _registered.add(font_name)
                except Exception:
                    return "Helvetica", False
            return font_name, is_cjk
    return "Helvetica", False


def _make_styles(font: str, is_cjk: bool) -> dict:
    wrap = "CJK" if is_cjk else "LTR"
    bold_font = font  # CID fonts have no bold variant; use same font for headings
    latin_bold = "Helvetica-Bold"

    return {
        "title": ParagraphStyle(
            "DocTitle",
            fontName=bold_font if is_cjk else latin_bold,
            fontSize=22,
            leading=30,
            spaceAfter=14,
            textColor=HexColor("#1a1a2e"),
            alignment=1,
            wordWrap=wrap,
        ),
        "heading": ParagraphStyle(
            "DocHeading",
            fontName=bold_font if is_cjk else latin_bold,
            fontSize=15,
            leading=22,
            spaceBefore=18,
            spaceAfter=6,
            textColor=HexColor("#16213e"),
            wordWrap=wrap,
        ),
        "subheading": ParagraphStyle(
            "DocSubheading",
            fontName=bold_font if is_cjk else latin_bold,
            fontSize=12,
            leading=18,
            spaceBefore=10,
            spaceAfter=4,
            textColor=HexColor("#0f3460"),
            wordWrap=wrap,
        ),
        "body": ParagraphStyle(
            "DocBody",
            fontName=font,
            fontSize=11,
            leading=17,
            spaceBefore=2,
            spaceAfter=8,
            textColor=HexColor("#222222"),
            wordWrap=wrap,
        ),
        "bullet": ParagraphStyle(
            "DocBullet",
            fontName=font,
            fontSize=11,
            leading=16,
            leftIndent=18,
            spaceBefore=2,
            spaceAfter=2,
            textColor=HexColor("#222222"),
            wordWrap=wrap,
        ),
        "table_header": ParagraphStyle(
            "TableHeader",
            fontName=font,
            fontSize=9,
            leading=12,
            textColor=colors.white,
            wordWrap=wrap,
        ),
        "table_cell": ParagraphStyle(
            "TableCell",
            fontName=font,
            fontSize=9,
            leading=12,
            textColor=HexColor("#222222"),
            wordWrap=wrap,
        ),
    }


class PDFGenerator(DocumentGenerator):
    def generate(self, content: Union[TextDocContent, TabularDocContent], output_path: Path) -> Path:
        font, is_cjk = _font_for_language(content.language)
        styles = _make_styles(font, is_cjk)

        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            rightMargin=2.5 * cm,
            leftMargin=2.5 * cm,
            topMargin=2.5 * cm,
            bottomMargin=2.5 * cm,
            title=content.title,
        )

        if isinstance(content, TextDocContent):
            story = self._text_story(content, styles)
        else:
            story = self._tabular_story(content, styles, font)

        doc.build(story)
        return output_path

    def _text_story(self, content: TextDocContent, styles: dict) -> list:
        story = []

        # Cover title
        story.append(Spacer(1, 1 * cm))
        story.append(Paragraph(content.title, styles["title"]))
        story.append(Spacer(1, 0.3 * cm))
        story.append(HRFlowable(width="100%", thickness=2, color=HexColor("#1a1a2e")))
        story.append(Spacer(1, 0.5 * cm))

        for block in content.sections:
            if block.type == "title":
                pass  # Already rendered above
            elif block.type == "heading":
                story.append(Paragraph(block.text or "", styles["heading"]))
            elif block.type == "subheading":
                story.append(Paragraph(block.text or "", styles["subheading"]))
            elif block.type == "body":
                for para in (block.text or "").split("\n\n"):
                    if para.strip():
                        story.append(Paragraph(para.strip(), styles["body"]))
            elif block.type == "bullet_list":
                for item in (block.items or []):
                    story.append(Paragraph(f"• {item}", styles["bullet"]))
                story.append(Spacer(1, 0.2 * cm))

        return story

    def _tabular_story(self, content: TabularDocContent, styles: dict, font: str) -> list:
        story = []
        story.append(Spacer(1, 0.5 * cm))
        story.append(Paragraph(content.title, styles["title"]))
        story.append(Spacer(1, 0.4 * cm))

        page_width = A4[0] - 5 * cm  # usable width

        for sheet in content.sheets:
            story.append(Paragraph(sheet.name, styles["heading"]))
            story.append(Spacer(1, 0.2 * cm))

            if not sheet.headers:
                continue

            col_count = len(sheet.headers)
            col_width = page_width / col_count

            # Build table data with Paragraph objects for proper wrapping
            header_row = [
                Paragraph(str(h), styles["table_header"]) for h in sheet.headers
            ]
            data_rows = [
                [
                    Paragraph(str(cell) if cell is not None else "", styles["table_cell"])
                    for cell in row[:col_count]
                ]
                for row in sheet.rows
            ]

            table_data = [header_row] + data_rows
            col_widths = [col_width] * col_count

            t = Table(table_data, colWidths=col_widths, repeatRows=1)
            t.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1a1a2e")),
                        ("FONTNAME", (0, 0), (-1, -1), font),
                        ("FONTSIZE", (0, 0), (-1, -1), 9),
                        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#cccccc")),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, HexColor("#f4f4f8")]),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                        ("LEFTPADDING", (0, 0), (-1, -1), 6),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            story.append(t)
            story.append(Spacer(1, 0.6 * cm))

        return story
