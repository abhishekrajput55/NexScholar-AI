"""Compares several papers, using their saved summaries."""
import re
from pathlib import Path

from modules.paper_summary import summarize_paper

PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "compare_prompt.txt"


def get_or_make_summary(llm, store, db, paper_id: str, model_name: str) -> str:
    saved = db.get_summary(paper_id)
    if saved:
        return saved["summary_text"]
    text, shortened = summarize_paper(llm, store, paper_id)
    db.save_summary(paper_id, text, shortened, model_name)
    return text


def compare_papers(llm, store, db, papers: dict[str, str], model_name: str) -> str:
    """papers maps paper_id -> file name (2 to 4 papers)."""
    if not 2 <= len(papers) <= 4:
        raise ValueError("Choose 2 to 4 papers.")
    blocks = []
    for number, (paper_id, name) in enumerate(papers.items(), start=1):
        summary = get_or_make_summary(llm, store, db, paper_id, model_name)
        blocks.append(f"### Paper {number}: {name}\n{summary}")
    prompt = PROMPT_FILE.read_text(encoding="utf-8").replace("{papers}", "\n\n".join(blocks))
    result = llm.generate(prompt)
    # safety net: turn stray <br> tags (and their bullet dashes) into semicolons
    return re.sub(r"\s*<br\s*/?>\s*-?\s*", "; ", result)