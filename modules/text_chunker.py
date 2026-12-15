"""Cuts each page into small overlapping pieces."""


def split_words(text: str, size: int, overlap: int) -> list[str]:
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("Overlap must be 0 or more and smaller than chunk size.")
    words = text.split()
    pieces = []
    for start in range(0, len(words), size - overlap):
        pieces.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
    return pieces


def chunk_paper(paper: dict, size: int, overlap: int) -> list[dict]:
    chunks = []
    for page in paper["pages"]:
        pieces = split_words(page["text"], size, overlap)
        for index, text in enumerate(pieces, start=1):
            chunks.append({
                "chunk_id": f"{paper['doc_id']}_p{page['page_number']}_c{index}",
                "paper_id": paper["doc_id"],
                "file_name": paper["file_name"],
                "page_number": page["page_number"],
                "text": text,
            })
    return chunks