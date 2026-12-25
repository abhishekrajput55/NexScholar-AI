"""Finds the title, authors and year of a paper, and writes a reference line."""
import json
import re
from pathlib import Path

from modules.paper_summary import paper_text

PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "paper_info_prompt.txt"
MAX_WORDS = 700            # the title page is enough
MAX_TITLE = 300
MAX_AUTHORS = 500
EMPTY = {"title": "", "authors": "", "year": None}


def clean(text, limit: int) -> str:
    if not isinstance(text, str):
        return ""
    return re.sub(r"\s+", " ", text).strip()[:limit]


def valid_year(value) -> int | None:
    try:
        year = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    return year if 1900 <= year <= 2100 else None


def parse_details(raw: str) -> dict:
    """Reads the model's answer. Anything unusable gives empty fields (never an error)."""
    match = re.search(r"\{.*\}", raw or "", re.DOTALL)
    if not match:
        return dict(EMPTY)
    try:
        data = json.loads(match.group(0))
    except ValueError:
        return dict(EMPTY)
    if not isinstance(data, dict):
        return dict(EMPTY)
    return {"title": clean(data.get("title"), MAX_TITLE),
            "authors": clean(data.get("authors"), MAX_AUTHORS),
            "year": valid_year(data.get("year"))}


def suggest_details(llm, store, paper_id: str) -> dict:
    text = " ".join(paper_text(store, paper_id).split()[:MAX_WORDS])
    if not text:
        return dict(EMPTY)
    prompt = PROMPT_FILE.read_text(encoding="utf-8").replace("{text}", text)
    return parse_details(llm.generate(prompt))


def reference_text(paper: dict) -> str:
    """One reference line. The file name stays in it, because reviews cite papers by file name."""
    name, pages = paper["file_name"], paper.get("page_count")
    where = f"[{name}, {pages} pages]" if pages else f"[{name}]"
    title = (paper.get("paper_title") or "").strip()
    if not title:
        return f"{name} ({pages} pages)" if pages else name
    authors = (paper.get("authors") or "").strip()
    year = paper.get("publication_year")
    head = f"{authors} ({year or 'n.d.'}). " if authors else (f"({year}). " if year else "")
    return f"{head}{title}. {where}"