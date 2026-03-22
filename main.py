#!/usr/bin/env python3
"""
Document Generation Agent
Generates PDF, Word, Excel, and CSV files using AI (ChatGPT or Qwen).
"""

import os
import sys

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from config import AVAILABLE_MODELS, OUTPUT_DIR
from models.llm_client import LLMClient
from agent import DocumentAgent

load_dotenv()
console = Console()


def select_model() -> dict:
    """Display model menu and return the selected model config."""
    console.print(
        Panel(
            "[bold cyan]Document Generation Agent[/bold cyan]\n"
            "[dim]Generate PDF · Word · Excel · CSV in any language[/dim]",
            border_style="cyan",
            padding=(1, 4),
        )
    )

    table = Table(show_header=True, header_style="bold magenta", border_style="dim")
    table.add_column("#", style="cyan", width=3, justify="center")
    table.add_column("Model", style="bold white", min_width=24)
    table.add_column("Provider", style="yellow", width=10)
    table.add_column("Best For", style="green")

    for key, m in AVAILABLE_MODELS.items():
        table.add_row(key, m["display"], m["provider"].title(), m["best_for"])

    console.print(table)

    while True:
        choice = console.input("\n[bold]Select model (1-6):[/bold] ").strip()
        if choice in AVAILABLE_MODELS:
            return AVAILABLE_MODELS[choice]
        console.print("[red]Please enter a number from 1 to 6.[/red]")


def get_api_key(provider: str) -> str:
    """Get API key from environment or prompt the user."""
    env_var = "OPENAI_API_KEY" if provider == "openai" else "QWEN_API_KEY"
    api_key = os.getenv(env_var, "").strip()

    if not api_key:
        console.print(f"\n[yellow]{env_var} not found in environment.[/yellow]")
        api_key = console.input(f"Enter your {provider.title()} API key: ").strip()

    if not api_key:
        console.print("[red]API key is required. Exiting.[/red]")
        sys.exit(1)

    return api_key


def print_help():
    console.print(
        Panel(
            "[bold]Example requests:[/bold]\n\n"
            "  • Generate a 15-page PDF about Hong Kong laws for AI companies\n"
            "    in English, Traditional Chinese, and French\n\n"
            "  • Create a Word document about climate change policy in Spanish\n\n"
            "  • Make an Excel spreadsheet of Q1 2026 sales data for 3 regions\n\n"
            "  • Build a CSV file with 100 rows of sample employee records\n\n"
            "[dim]Type 'help' for this message · 'exit' to quit[/dim]",
            title="How to use",
            border_style="dim",
        )
    )


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)

    model_cfg = select_model()
    api_key = get_api_key(model_cfg["provider"])

    llm = LLMClient(
        model_name=model_cfg["name"],
        api_key=api_key,
        provider=model_cfg["provider"],
    )
    agent = DocumentAgent(llm)

    console.print(f"\n[green]✓ Connected to [bold]{model_cfg['display']}[/bold][/green]")
    console.print("[dim]Type 'help' for examples · 'exit' to quit[/dim]\n")

    while True:
        try:
            user_input = console.input("[bold green]You:[/bold green] ").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[cyan]Goodbye![/cyan]")
            break

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "bye", "q"):
            console.print("[cyan]Goodbye![/cyan]")
            break

        if user_input.lower() in ("help", "?"):
            print_help()
            continue

        try:
            response = agent.chat(user_input)
            console.print(f"\n[bold blue]Agent:[/bold blue] {response}\n")
        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted.[/yellow]\n")
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]\n")


if __name__ == "__main__":
    main()
