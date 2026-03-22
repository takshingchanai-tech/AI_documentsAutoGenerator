# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Does

A conversational CLI agent that generates documents (PDF, Word .docx, Excel .xlsx, CSV) on any topic in any language. The user describes what they want in plain English; the agent calls an AI model to write the content and saves the formatted files to `output/`.

Example: *"Generate a 15-page PDF about Hong Kong AI company laws in English, Traditional Chinese, and French"* → creates 3 separate files in `output/`.

## Running the Agent

```bash
# Install dependencies (one-time)
pip3 install -r requirements.txt

# Set API keys (copy .env.example → .env and fill in)
cp .env.example .env

# Run
python3 main.py
```

At startup the agent shows a model selection menu (GPT-4o, GPT-4o-mini, GPT-3.5-turbo, Qwen Max/Plus/Turbo) then enters a conversation loop.

## Running Tests

```bash
python3 -m pytest tests/ -v           # all tests
python3 -m pytest tests/test_generators.py -v   # just generators
python3 -m pytest tests/test_parser.py -v       # just parser
```

After adding or modifying features, always run the tests and verify all new functions work correctly before considering the task done.

## Architecture

```
main.py          → startup, model selection menu, REPL loop
agent.py         → DocumentAgent: routes messages to doc generation or chat
config.py        → model list, output dir, Qwen base URL
models/
  schemas.py     → Pydantic models: ParsedRequest, TextDocContent, TabularDocContent, Sheet, ContentBlock
  llm_client.py  → LLMClient: unified OpenAI/Qwen client (same SDK, different base_url)
generators/
  base.py        → abstract DocumentGenerator
  pdf_generator.py   → reportlab Platypus; CID fonts for CJK (no font downloads needed)
  word_generator.py  → python-docx
  excel_generator.py → openpyxl (multi-sheet, styled headers, auto column widths)
  csv_generator.py   → stdlib csv, utf-8-sig encoding
output/          → all generated files land here (git-ignored)
```

## Key Design Decisions

**Qwen uses the same OpenAI SDK** — only `base_url` differs (`https://dashscope-intl.aliyuncs.com/compatible-mode/v1`). No separate Qwen SDK needed.

**PDF multilingual support via built-in CID fonts** — no font file downloads. ReportLab ships with CID font definitions for CJK:
- Traditional Chinese → `MHei-Medium`
- Simplified Chinese → `STSong-Light`
- Japanese → `HeiseiMin-W3`
- Korean → `HYSMyeongJo-Medium`
- Latin scripts → `Helvetica` (built-in)

CID fonts require the PDF viewer to have Asian font packs (works in Adobe Reader, macOS Preview, Chrome).

**Two-stage AI pipeline**: `parse_request()` (small call, extracts `doc_type/topic/languages/page_count`) → `generate_text_content()` or `generate_tabular_content()` (large call, ~8000 max_tokens, returns structured JSON validated by Pydantic).

**Content JSON schemas**: Text docs use `{title, sections: [{type, text, items}]}`. Tabular docs use `{title, sheets: [{name, headers, rows}]}`.

## Development Workflow

After building or adding new features, always run the tests and check the logs until every new function and feature works properly.
