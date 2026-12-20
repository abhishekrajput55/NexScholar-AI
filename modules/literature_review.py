"""Writes a literature review from the saved summaries of several papers."""
import re
from pathlib import Path

from modules.paper_compare import get_or_make_summary

PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "review_prompt.txt"


def write_review(llm, store, db, papers: dict[str, str], model_name: str) -> str:
    """papers maps paper_id -> file name (2 to 5 papers)."""
    if not 2 <= len(papers) <= 5:
        raise ValueError("Choose 2 to 5 papers.")
    blocks = []
    for paper_id, name in papers.items():
        summary = get_or_make_summary(llm, store, db, paper_id, model_name)
        blocks.append(f"### File name: {name}\n{summary}")
    prompt = PROMPT_FILE.read_text(encoding="utf-8").replace("{papers}", "\n\n".join(blocks))
    result = llm.generate(prompt)
    return re.sub(r"\s*<br\s*/?>\s*", " ", result)