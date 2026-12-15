"""Reads a PDF and returns clean text, page by page."""
import hashlib
import re

import pymupdf


class PDFError(Exception):
    """A readable error for the screen."""


KEEP_HYPHEN = {"self", "multi", "cross", "non", "well"}


def join_word(match: re.Match) -> str:
    first, second = match.groups()
    hyphen = "-" if first.lower() in KEEP_HYPHEN else ""
    return first + hyphen + second


def clean_text(text: str) -> str:
    # join words split at the end of a line
    text = re.sub(r"\b([A-Za-z]+)-\n([a-z]+)(?![a-z-])", join_word, text)
    text = re.sub(r"-\n", "-", text)        # keep real hyphens
    text = re.sub(r"[ \t]+", " ", text)      # extra spaces
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)   # extra blank lines
    return text.strip()


def extract_pdf(file_name: str, data: bytes, max_mb: int) -> dict:
    if len(data) > max_mb * 1024 * 1024:
        raise PDFError(f"File is larger than {max_mb} MB.")
    if b"%PDF" not in data[:1024]:
        raise PDFError("This is not a valid PDF file.")

    try:
        with pymupdf.open(stream=data, filetype="pdf") as document:
            if document.needs_pass:
                raise PDFError("This PDF is password protected.")
            pages = [
                {"page_number": number, "text": clean_text(page.get_text())}
                for number, page in enumerate(document, start=1)
            ]
    except PDFError:
        raise
    except Exception as error:
        raise PDFError("This PDF is damaged and cannot be read.") from error

    if not pages:
        raise PDFError("This PDF has no readable pages.")
    empty_pages = [p["page_number"] for p in pages if len(p["text"]) < 20]
    if len(empty_pages) == len(pages):
        raise PDFError("No text found. It may be a scanned PDF, which needs OCR.")

    return {
        "doc_id": hashlib.sha256(data).hexdigest()[:16],
        "file_name": file_name,
        "page_count": len(pages),
        "pages": pages,
        "empty_pages": empty_pages,
    }