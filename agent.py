from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

from config import OUTPUT_DIR
from generators.csv_generator import CSVGenerator
from generators.excel_generator import ExcelGenerator
from generators.pdf_generator import PDFGenerator
from generators.word_generator import WordGenerator
from models.llm_client import LLMClient
from models.schemas import ParsedRequest

console = Console()

_GENERATORS = {
    "pdf": PDFGenerator(),
    "docx": WordGenerator(),
    "xlsx": ExcelGenerator(),
    "csv": CSVGenerator(),
}

_EXT_LABELS = {
    "pdf": "PDF",
    "docx": "Word",
    "xlsx": "Excel",
    "csv": "CSV",
}


class DocumentAgent:
    def __init__(self, llm: LLMClient):
        self.llm = llm
        self._history: list = []  # conversation history for chat mode

    def chat(self, user_message: str) -> str:
        """Process a user message. Returns the agent's text response."""
        with console.status("[bold blue]Thinking...[/bold blue]", spinner="dots"):
            parsed = self.llm.parse_request(user_message)

        if parsed:
            return self._handle_document_request(parsed, user_message)

        # Regular conversation
        self._history.append({"role": "user", "content": user_message})
        system = {
            "role": "system",
            "content": (
                "You are a helpful document generation assistant. "
                "You can generate PDF, Word, Excel, and CSV files on any topic, "
                "in multiple languages. Help users craft their requests clearly."
            ),
        }
        response = self.llm.chat([system] + self._history[-10:], max_tokens=1024)
        self._history.append({"role": "assistant", "content": response})
        return response

    def _handle_document_request(self, request: ParsedRequest, original: str) -> str:
        """Orchestrate document generation for all requested languages."""
        lang_list = ", ".join(request.languages)
        doc_label = _EXT_LABELS[request.doc_type]

        console.print()
        console.print(
            Panel(
                f"[bold]Type:[/bold]      [cyan]{doc_label}[/cyan]\n"
                f"[bold]Topic:[/bold]     [cyan]{request.topic}[/cyan]\n"
                f"[bold]Languages:[/bold] [cyan]{lang_list}[/cyan]\n"
                f"[bold]Pages/Size:[/bold] [cyan]{request.page_count} pages per file[/cyan]",
                title="[bold green]Document Generation Plan[/bold green]",
                border_style="green",
            )
        )

        generated = []
        total = len(request.languages)

        for i, language in enumerate(request.languages, 1):
            console.print(
                f"\n[bold]\\[{i}/{total}][/bold] Generating [cyan]{language}[/cyan] version..."
            )

            # Generate content
            try:
                with console.status(f"  [blue]Asking AI to write {language} content...[/blue]"):
                    if request.is_tabular:
                        content = self.llm.generate_tabular_content(
                            request.topic, language, request.page_count * 30
                        )
                    else:
                        content = self.llm.generate_text_content(
                            request.topic, language, request.page_count
                        )
                console.print("  [green]✓[/green] Content ready")
            except Exception as e:
                console.print(f"  [red]✗ Content generation failed: {e}[/red]")
                continue

            # Build output path
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            lang_slug = language.lower().replace(" ", "_").replace("-", "_")
            filename = f"{request.filename_prefix}_{lang_slug}_{timestamp}.{request.doc_type}"
            filepath = OUTPUT_DIR / filename

            # Create document
            try:
                with console.status(f"  [blue]Creating {doc_label} file...[/blue]"):
                    generator = _GENERATORS[request.doc_type]
                    saved_path = generator.generate(content, filepath)
                console.print(f"  [green]✓[/green] Saved → [bold]{saved_path}[/bold]")
                generated.append(str(saved_path))
            except Exception as e:
                console.print(f"  [red]✗ File creation failed: {e}[/red]")
                continue

        console.print()
        if generated:
            file_word = "file" if len(generated) == 1 else "files"
            paths = "\n".join(f"  • {p}" for p in generated)
            return f"Done! Generated {len(generated)} {file_word}:\n{paths}"
        else:
            return "No files were generated. Please check the errors above and try again."
