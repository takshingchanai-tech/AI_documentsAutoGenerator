# AI Documents Auto Generator

A conversational CLI agent that generates professional documents — PDF, Word, Excel, and CSV — on any topic in any language, powered by OpenAI (ChatGPT) or Qwen (International).

## What It Does

Tell the agent in plain English what you need. It writes the content using AI, formats the file, and saves it to the `output/` folder.

**Example:**
> *"Generate a 15-page PDF about Hong Kong laws to start an AI company in English, Traditional Chinese, and French"*

Result — 3 files created automatically:
```
output/hk_ai_laws_english_20260322_143021.pdf
output/hk_ai_laws_traditional_chinese_20260322_143025.pdf
output/hk_ai_laws_french_20260322_143029.pdf
```

## Supported Formats

| Format | Extension | Notes |
|--------|-----------|-------|
| PDF | `.pdf` | Multilingual, styled layout |
| Word | `.docx` | Headings, paragraphs, tables |
| Excel | `.xlsx` | Multi-sheet, styled headers |
| CSV | `.csv` | UTF-8 BOM (Excel compatible) |

## Supported Languages

Any language the AI model supports. Built-in optimized font support for:
- English, French, Spanish, German, Portuguese (and all Latin-script languages)
- Traditional Chinese (繁體中文) — Hong Kong / Taiwan
- Simplified Chinese (简体中文)
- Japanese (日本語)
- Korean (한국어)

## Supported AI Models

| # | Model | Provider |
|---|-------|----------|
| 1 | GPT-4o | OpenAI |
| 2 | GPT-4o Mini | OpenAI |
| 3 | GPT-3.5 Turbo | OpenAI |
| 4 | Qwen Max | Qwen International |
| 5 | Qwen Plus | Qwen International |
| 6 | Qwen Turbo | Qwen International |

## Setup

### 1. Install dependencies

```bash
pip3 install -r requirements.txt
```

### 2. Configure API keys

```bash
cp .env.example .env
```

Edit `.env` and add your keys:

```env
# OpenAI (for GPT models)
OPENAI_API_KEY=sk-...

# Qwen International (for Qwen models)
QWEN_API_KEY=sk-...
```

You only need the key for whichever provider you plan to use.

### 3. Run

```bash
python3 main.py
```

## Usage

On startup, select a model (1–6). Then type your request:

```
You: Create a 10-page Word document about Hong Kong fintech regulations in English and Traditional Chinese

[1/2] Generating English version...
  ✓ Content ready
  ✓ Saved → output/hk_fintech_regulations_english_20260322.docx

[2/2] Generating Traditional Chinese version...
  ✓ Content ready
  ✓ Saved → output/hk_fintech_regulations_traditional_chinese_20260322.docx

Agent: Done! Generated 2 files.
```

More examples:
```
You: Make an Excel spreadsheet of Q1 2026 sales data across 3 regions with 50 rows
You: Generate a CSV file with 100 sample employee records in Japanese
You: Build a 5-page PDF about Python best practices in Spanish
```

Type `help` for example requests, `exit` to quit.

## Project Structure

```
main.py              ← startup, model menu, conversation loop
agent.py             ← routes messages to doc generation or chat
config.py            ← model list, output directory, Qwen endpoint
models/
  schemas.py         ← Pydantic data models (ParsedRequest, TextDocContent, etc.)
  llm_client.py      ← unified OpenAI/Qwen client + request/content generation
generators/
  pdf_generator.py   ← reportlab with built-in CJK fonts (no downloads)
  word_generator.py  ← python-docx
  excel_generator.py ← openpyxl, multi-sheet, auto column widths
  csv_generator.py   ← stdlib csv, UTF-8 BOM
tests/               ← 42 tests covering all generators and schemas
output/              ← generated files saved here (git-ignored)
```

## Running Tests

```bash
python3 -m pytest tests/ -v
```

## Requirements

- Python 3.9+
- An OpenAI API key **or** a Qwen (DashScope) International API key
