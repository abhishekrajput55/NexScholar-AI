"""Builds a paper summary from its stored chunks."""
import re
from pathlib import Path

PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "paper_summary_prompt.txt"
MAX_WORDS = 30000   # safety limit for very long papers
ID_PATTERN = re.compile(r"_p(\d+)_c(\d+)$")


def paper_text(store, paper_id: str) -> str:
    """Return the paper's chunks in page order, each marked with its page."""
    data = store.collection.get(where={"paper_id": paper_id}, include=["documents"])
    parts = []
    for chunk_id, text in zip(data["ids"], data["documents"]):
        match = ID_PATTERN.search(chunk_id)
        if match:
            parts.append((int(match.group(1)), int(match.group(2)), text))
    parts.sort()
    return "\n".join(f"[Page {page}] {text}" for page, _, text in parts)


def summarize_paper(llm, store, paper_id: str) -> tuple[str, bool]:
    """Return (summary, was_shortened)."""
    text = paper_text(store, paper_id)
    if not text.strip():
        return "No saved text was found for this paper.", False
    words = text.split()
    shortened = len(words) > MAX_WORDS
    if shortened:
        text = " ".join(words[:MAX_WORDS])
    prompt = PROMPT_FILE.read_text(encoding="utf-8").replace("{text}", text)
    return llm.generate(prompt), shortened