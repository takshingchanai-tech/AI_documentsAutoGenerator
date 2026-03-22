from pathlib import Path
from typing import Union

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from generators.base import DocumentGenerator
from models.schemas import TabularDocContent, TextDocContent

_HEADER_FILL = PatternFill("solid", fgColor="1A1A2E")
_ALT_FILL = PatternFill("solid", fgColor="F4F4F8")
_HEADER_FONT = Font(bold=True, color="FFFFFF", size=10)
_BODY_FONT = Font(size=10)
_THIN_BORDER = Border(
    left=Side(style="thin", color="CCCCCC"),
    right=Side(style="thin", color="CCCCCC"),
    top=Side(style="thin", color="CCCCCC"),
    bottom=Side(style="thin", color="CCCCCC"),
)


class ExcelGenerator(DocumentGenerator):
    def generate(self, content: Union[TabularDocContent, TextDocContent], output_path: Path) -> Path:
        wb = Workbook()
        wb.remove(wb.active)  # Remove default empty sheet

        if isinstance(content, TabularDocContent):
            for sheet in content.sheets:
                self._write_sheet(wb, sheet.name, sheet.headers, sheet.rows)
        else:
            # Text content: put sections in a two-column sheet
            self._write_text_as_sheet(wb, content)

        wb.save(str(output_path))
        return output_path

    def _write_sheet(self, wb: Workbook, name: str, headers: list, rows: list):
        ws = wb.create_sheet(title=name or "Sheet")

        # Header row
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_idx, value=str(header))
            cell.font = _HEADER_FONT
            cell.fill = _HEADER_FILL
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = _THIN_BORDER

        # Data rows
        for row_idx, row in enumerate(rows, 2):
            fill = _ALT_FILL if row_idx % 2 == 0 else None
            for col_idx, value in enumerate(row[: len(headers)], 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.font = _BODY_FONT
                cell.alignment = Alignment(vertical="center", wrap_text=True)
                cell.border = _THIN_BORDER
                if fill:
                    cell.fill = fill

        # Auto-fit column widths (cap at 50)
        for col_idx, header in enumerate(headers, 1):
            col_letter = get_column_letter(col_idx)
            max_len = len(str(header))
            for row in rows:
                try:
                    val_len = len(str(row[col_idx - 1])) if row[col_idx - 1] is not None else 0
                    max_len = max(max_len, val_len)
                except IndexError:
                    pass
            ws.column_dimensions[col_letter].width = min(max_len + 4, 50)

        ws.freeze_panes = "A2"

    def _write_text_as_sheet(self, wb: Workbook, content: TextDocContent):
        ws = wb.create_sheet(title="Content")

        # Write header
        for col_idx, header in enumerate(["Section", "Content"], 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = _HEADER_FONT
            cell.fill = _HEADER_FILL
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = _THIN_BORDER

        row_idx = 2
        for block in content.sections:
            if block.type in ("heading", "subheading", "title"):
                label = block.type.capitalize()
                text = block.text or ""
            elif block.type == "body":
                label = "Content"
                text = block.text or ""
            elif block.type == "bullet_list":
                label = "List"
                text = "\n".join(f"• {item}" for item in (block.items or []))
            else:
                continue

            fill = _ALT_FILL if row_idx % 2 == 0 else None
            for col_idx, value in enumerate([label, text], 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.font = _BODY_FONT
                cell.alignment = Alignment(vertical="top", wrap_text=True)
                cell.border = _THIN_BORDER
                if fill:
                    cell.fill = fill

            row_idx += 1

        ws.column_dimensions["A"].width = 15
        ws.column_dimensions["B"].width = 80
        ws.freeze_panes = "A2"
