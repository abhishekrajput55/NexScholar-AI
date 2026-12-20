"""Finds possible research gaps from the saved summaries of several papers."""
import re
from pathlib import Path

from modules.paper_compare import get_or_make_summary

PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "gap_prompt.txt"


def find_gaps(llm, store, db, papers: dict[str, str], model_name: str) -> str:
    """papers maps paper_id -> file name (1 to 5 papers)."""
    if not 1 <= len(papers) <= 5:
        raise ValueError("Choose 1 to 5 papers.")
    blocks = []
    for number, (paper_id, name) in enumerate(papers.items(), start=1):
        summary = get_or_make_summary(llm, store, db, paper_id, model_name)
        blocks.append(f"### Paper {number}: {name}\n{summary}")
    prompt = PROMPT_FILE.read_text(encoding="utf-8").replace("{papers}", "\n\n".join(blocks))
    result = llm.generate(prompt)
    # safety net: turn stray <br> tags (and their bullet dashes) into semicolons
    return re.sub(r"\s*<br\s*/?>\s*-?\s*", "; ", result)