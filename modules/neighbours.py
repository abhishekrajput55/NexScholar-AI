"""Adds the continuation of a passage that was cut off at the end of its page.

Why: chunks never cross a page. If the best passage is the LAST piece of a page, the
text usually carries on at the top of the next page (a list, a table, a sentence).
We add that next piece as an extra passage. It keeps its own page number, so the
citations stay exact. Nothing is re-embedded.
"""
import re

CHUNK_ID = re.compile(r"^(?P<paper>.+)_p(?P<page>\d+)_c(?P<index>\d+)$")
MAX_EXTRA = 2


def split_id(chunk_id: str) -> tuple[str, int, int] | None:
    match = CHUNK_ID.match(chunk_id)
    if not match:
        return None
    return match["paper"], int(match["page"]), int(match["index"])


def add_continuations(hits: list[dict], store, max_extra: int = MAX_EXTRA) -> list[dict]:
    """hits: search results (best first). Returns hits + up to max_extra continuation passages."""
    have = {h["chunk_id"] for h in hits}
    extras = []
    for hit in hits:
        if len(extras) >= max_extra:
            break
        parts = split_id(hit["chunk_id"])
        if parts is None:
            continue
        paper, page, index = parts
        same_page_next = f"{paper}_p{page}_c{index + 1}"
        next_page_first = f"{paper}_p{page + 1}_c1"
        found = store.get_chunks([same_page_next, next_page_first])
        if same_page_next in found:           # the page goes on: overlap already covers it
            continue
        record = found.get(next_page_first)
        if record is None or next_page_first in have:
            continue
        have.add(next_page_first)
        extras.append({**record, "score": 0.0, "context": True})
    return hits + extras