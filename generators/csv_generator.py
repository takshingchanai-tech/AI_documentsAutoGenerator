import csv
from pathlib import Path
from typing import Union

from generators.base import DocumentGenerator
from models.schemas import TabularDocContent, TextDocContent


class CSVGenerator(DocumentGenerator):
    def generate(self, content: Union[TabularDocContent, TextDocContent], output_path: Path) -> Path:
        if isinstance(content, TabularDocContent):
            # Use the first sheet for CSV (one sheet per file)
            sheet = content.sheets[0] if content.sheets else None
            if sheet:
                self._write_sheet(output_path, sheet.headers, sheet.rows)
            else:
                output_path.write_text("", encoding="utf-8-sig")
        else:
            # Text content: two-column CSV (Section, Content)
            self._write_text(output_path, content)

        return output_path

    def _write_sheet(self, path: Path, headers: list, rows: list):
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for row in rows:
                writer.writerow([str(v) if v is not None else "" for v in row])

    def _write_text(self, path: Path, content: TextDocContent):
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Section", "Content"])
            for block in content.sections:
                if block.type in ("heading", "subheading", "title"):
                    writer.writerow([block.type.capitalize(), block.text or ""])
                elif block.type == "body":
                    writer.writerow(["Content", block.text or ""])
                elif block.type == "bullet_list":
                    for item in (block.items or []):
                        writer.writerow(["• Item", item])
