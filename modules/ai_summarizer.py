"""Builds the summary prompt and asks the AI."""
from pathlib import Path

from modules.llm_client import GeminiClient, LLMError

PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "summary_prompt.txt"


def build_summary_prompt(paper_text: str) -> str:
    if not paper_text.strip():
        raise LLMError("Please paste some paper text first.")
    template = PROMPT_FILE.read_text(encoding="utf-8")
    return template.replace("{paper_text}", paper_text.strip())


def summarize(llm: GeminiClient, paper_text: str) -> str:
    return llm.generate(build_summary_prompt(paper_text))