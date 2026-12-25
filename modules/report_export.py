"""Builds one Word report for a whole project."""
import re
from datetime import datetime, timezone
from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from modules.docx_export import add_text
from modules.paper_info import reference_text

HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
BULLET = re.compile(r"^(\s*)[-*]\s+(.*)$")
NUMBERED = re.compile(r"^(\s*)(\d+)\.\s+(.*)$")
SEPARATOR = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")


def split_row(line: str) -> list[str]:
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    return cells


def add_table(document, rows: list[list[str]]) -> None:
    columns = max(len(row) for row in rows)
    table = document.add_table(rows=len(rows), cols=columns)
    table.style = "Table Grid"
    for r, row in enumerate(rows):
        for c in range(columns):
            cell = table.cell(r, c)
            text = row[c] if c < len(row) else ""
            add_text(cell.paragraphs[0], text)
            if r == 0:
                for run in cell.paragraphs[0].runs:
                    run.bold = True
    document.add_paragraph()


def add_markdown(document, text: str, shift: int = 0) -> None:
    """Write simple Markdown (headings, paragraphs, lists, tables) into the document."""
    lines = text.strip().split("\n")
    paragraph_lines: list[str] = []

    def flush() -> None:
        if paragraph_lines:
            body = document.add_paragraph()
            body.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_text(body, " ".join(paragraph_lines))
            paragraph_lines.clear()

    index = 0
    while index < len(lines):
        line = lines[index].rstrip()
        if not line.strip():
            flush()
        elif line.lstrip().startswith("|"):
            flush()
            block = []
            while index < len(lines) and lines[index].lstrip().startswith("|"):
                block.append(lines[index])
                index += 1
            rows = [split_row(row) for row in block if not SEPARATOR.match(row.strip())]
            if rows:
                add_table(document, rows)
            continue
        elif HEADING.match(line.strip()):
            flush()
            match = HEADING.match(line.strip())
            document.add_heading(match.group(2).strip(), level=min(len(match.group(1)) + shift, 4))
        elif BULLET.match(line):
            flush()
            match = BULLET.match(line)
            style = "List Bullet 2" if len(match.group(1)) >= 2 else "List Bullet"
            add_text(document.add_paragraph(style=style), match.group(2))
        elif NUMBERED.match(line):
            flush()
            match = NUMBERED.match(line)
            item = document.add_paragraph()
            item.paragraph_format.left_indent = Cm(0.6)
            item.paragraph_format.first_line_indent = Cm(-0.6)
            add_text(item, f"{match.group(2)}. {match.group(3)}")
        else:
            paragraph_lines.append(line.strip())
        index += 1
    flush()


def sources_line(sources: list[dict]) -> str:
    if not sources:
        return "Sources: none saved for this answer."
    return "Sources: " + "; ".join(
        f"[{s['number']}] {s['file_name']}, page {s['page_number']}" for s in sources)


def build_report(project: dict, papers: list[dict], summaries: dict[str, str],
                 analyses: list[dict], reviews: list[dict],
                 chats: list[dict] | None = None) -> bytes:
    """papers: rows with file_name, page_count, processing_status, paper_id.
    summaries maps paper_id -> summary text.
    chats: saved questions, oldest first, rows with question, answer, sources, created_at."""
    document = Document()
    document.styles["Normal"].font.name = "Calibri"
    document.styles["Normal"].font.size = Pt(11)

    document.add_heading(f"Project report: {project['project_title']}", level=0)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    info = document.add_paragraph()
    info.add_run(f"Created: {now} UTC").italic = True
    if project.get("description"):
        document.add_paragraph(project["description"])
    note = document.add_paragraph()
    note.add_run("AI-assisted report built from paper summaries with Gemini. Every claim "
                 "and citation must be checked against the original papers before use.").italic = True

    document.add_heading("1. Papers", level=1)
    if papers:
        add_table(document, [["Paper", "Pages", "Status"]] + [
            [p["file_name"], str(p["page_count"]), p["processing_status"]] for p in papers])
    else:
        document.add_paragraph("No papers saved in this project.")

    document.add_heading("2. Paper summaries", level=1)
    shown = 0
    for paper in papers:
        text = summaries.get(paper["paper_id"])
        if text:
            document.add_heading(paper["file_name"], level=2)
            add_markdown(document, text, shift=1)
            shown += 1
    if not shown:
        document.add_paragraph("No summaries saved yet.")

    for number, (kind, title) in enumerate(
            [("comparison", "Paper comparisons"), ("gaps", "Research gap analyses")], start=3):
        document.add_heading(f"{number}. {title}", level=1)
        items = [a for a in analyses if a["kind"] == kind]
        if not items:
            document.add_paragraph("None saved yet.")
        for item in items:
            document.add_heading(f"{item['paper_names']} ({item['created_at']} UTC)", level=2)
            add_markdown(document, item["content"], shift=1)

    document.add_heading("5. Literature reviews", level=1)
    if not reviews:
        document.add_paragraph("None saved yet.")
    for review in reviews:
        document.add_heading(f"{review['review_title']} ({review['created_at']} UTC)", level=2)
        add_markdown(document, review["review_content"], shift=1)

    document.add_heading("6. Questions and answers", level=1)
    if not chats:
        document.add_paragraph("No questions saved yet.")
    for item in chats or []:
        question = document.add_paragraph()
        question.paragraph_format.space_before = Pt(8)
        question.add_run(f"Q: {item['question']}").bold = True
        add_markdown(document, item["answer"])
        document.add_paragraph().add_run(sources_line(item.get("sources", []))).italic = True
    if chats:
        document.add_paragraph(
            "Answers are AI-generated from the cited passages. Check each one against the page.",
        ).runs[0].italic = True

    document.add_heading("7. References", level=1)
    for number, paper in enumerate(papers, start=1):
        document.add_paragraph(f"{number}. {reference_text(paper)}")
    if any(not p.get("paper_title") for p in papers):
        document.add_paragraph(
            "Note: papers without saved details are listed by file name only. Add the "
            "authors, year, title and venue before submitting.").runs[0].italic = True
    elif papers:
        document.add_paragraph(
            "Note: titles, authors and years were entered or confirmed by the user. "
            "The venue is not included.").runs[0].italic = True

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()