import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"

QWEN_BASE_URL = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"

AVAILABLE_MODELS = {
    "1": {
        "name": "gpt-4o",
        "provider": "openai",
        "display": "GPT-4o",
        "best_for": "Best quality, complex documents",
    },
    "2": {
        "name": "gpt-4o-mini",
        "provider": "openai",
        "display": "GPT-4o Mini",
        "best_for": "Fast & cost-effective",
    },
    "3": {
        "name": "gpt-3.5-turbo",
        "provider": "openai",
        "display": "GPT-3.5 Turbo",
        "best_for": "Economy option",
    },
    "4": {
        "name": "qwen-max",
        "provider": "qwen",
        "display": "Qwen Max (International)",
        "best_for": "Best Qwen, strong in Chinese",
    },
    "5": {
        "name": "qwen-plus",
        "provider": "qwen",
        "display": "Qwen Plus (International)",
        "best_for": "Balanced speed & quality",
    },
    "6": {
        "name": "qwen-turbo",
        "provider": "qwen",
        "display": "Qwen Turbo (International)",
        "best_for": "Fastest Qwen response",
    },
}
