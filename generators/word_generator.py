from pathlib import Path
from typing import Union

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from generators.base import DocumentGenerator
from models.schemas import TabularDocContent, TextDocContent


def _set_cell_bg(cell, hex_color: str):
    """Set table cell background color."""
    from docx.oxml import OxmlElement
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


class WordGenerator(DocumentGenerator):
    def generate(self, content: Union[TextDocContent, TabularDocContent], output_path: Path) -> Path:
        doc = Document()

        # Page margins
        for section in doc.sections:
            section.top_margin = Cm(2.5)
            section.bottom_margin = Cm(2.5)
            section.left_margin = Cm(2.5)
            section.right_margin = Cm(2.5)

        # Core properties
        doc.core_properties.title = content.title
        doc.core_properties.author = "Document Generation Agent"

        if isinstance(content, TextDocContent):
            self._build_text(doc, content)
        else:
            self._build_tabular(doc, content)

        doc.save(str(output_path))
        return output_path

    def _build_text(self, doc: Document, content: TextDocContent):
        # Document title
        title_para = doc.add_paragraph()
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title_para.add_run(content.title)
        run.bold = True
        run.font.size = Pt(22)
        run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x2E)

        doc.add_paragraph()  # spacer

        for block in content.sections:
            if block.type == "title":
                pass  # Already added above

            elif block.type == "heading":
                h = doc.add_heading(block.text or "", level=1)
                for run in h.runs:
                    run.font.color.rgb = RGBColor(0x16, 0x21, 0x3E)

            elif block.type == "subheading":
                h = doc.add_heading(block.text or "", level=2)
                for run in h.runs:
                    run.font.color.rgb = RGBColor(0x0F, 0x34, 0x60)

            elif block.type == "body":
                for para_text in (block.text or "").split("\n\n"):
                    if para_text.strip():
                        p = doc.add_paragraph(para_text.strip())
                        p.paragraph_format.space_after = Pt(8)

            elif block.type == "bullet_list":
                for item in (block.items or []):
                    doc.add_paragraph(item, style="List Bullet")

    def _build_tabular(self, doc: Document, content: TabularDocContent):
        # Title
        title_para = doc.add_paragraph()
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title_para.add_run(content.title)
        run.bold = True
        run.font.size = Pt(18)
        run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x2E)

        for sheet in content.sheets:
            doc.add_paragraph()
            h = doc.add_heading(sheet.name, level=1)
            for run in h.runs:
                run.font.color.rgb = RGBColor(0x16, 0x21, 0x3E)

            if not sheet.headers:
                continue

            col_count = len(sheet.headers)
            row_count = len(sheet.rows)

            table = doc.add_table(rows=1 + row_count, cols=col_count)
            table.style = "Table Grid"

            # Header row
            header_row = table.rows[0]
            for i, header in enumerate(sheet.headers):
                cell = header_row.cells[i]
                cell.text = str(header)
                _set_cell_bg(cell, "1a1a2e")
                run = cell.paragraphs[0].runs[0]
                run.bold = True
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                run.font.size = Pt(10)

            # Data rows
            for r_idx, row in enumerate(sheet.rows):
                table_row = table.rows[r_idx + 1]
                bg = "f4f4f8" if r_idx % 2 else "ffffff"
                for c_idx, cell_val in enumerate(row[:col_count]):
                    cell = table_row.cells[c_idx]
                    cell.text = str(cell_val) if cell_val is not None else ""
                    _set_cell_bg(cell, bg)
                    for run in cell.paragraphs[0].runs:
                        run.font.size = Pt(10)
