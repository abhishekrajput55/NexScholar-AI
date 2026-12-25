"""Turns a saved literature review into a Word (.docx) file."""
import re
from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

TOKEN = re.compile(r"\*\*(.+?)\*\*|\$(.+?)\$|`([^`]+)`")
SCRIPT = re.compile(r"_\{(.+?)\}|\^\{(.+?)\}")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


def papers_cited(review_text: str, project_papers: dict[str, str]) -> list[str]:
    """File names of the project's papers that the review mentions, sorted."""
    return sorted({name for name in project_papers.values() if name in review_text})


def add_math(paragraph, expression: str) -> None:
    """Show a simple LaTeX formula such as \\text{BERT}_{\\text{BASE}} as BERT with a subscript."""
    expression = re.sub(r"\\text\{(.*?)\}", r"\1", expression)
    expression = (expression.replace("\\times", "x").replace("\\approx", "~")
                  .replace("\\%", "%").replace("\\", ""))
    position = 0
    for match in SCRIPT.finditer(expression):
        paragraph.add_run(expression[position:match.start()])
        run = paragraph.add_run(match.group(1) or match.group(2))
        run.font.subscript = match.group(1) is not None
        run.font.superscript = match.group(2) is not None
        position = match.end()
    paragraph.add_run(expression[position:])


def add_text(paragraph, text: str) -> None:
    """Add text to a paragraph: **bold** becomes bold, $formula$ becomes plain text,
    `code` gets a code font."""
    position = 0
    for match in TOKEN.finditer(text):
        formula = match.group(2)
        if formula is not None:
            after = text[match.end():match.end() + 1]
            if formula != formula.strip() or after.isdigit():
                continue                   # something like "$5 and $10": keep as written
        paragraph.add_run(text[position:match.start()])
        if match.group(1) is not None:
            paragraph.add_run(match.group(1)).bold = True
        elif match.group(3) is not None:
            paragraph.add_run(match.group(3)).font.name = "Consolas"
        else:
            add_math(paragraph, formula)
        position = match.end()
    paragraph.add_run(text[position:])


def review_to_docx(title: str, project_name: str, created_at: str,
                   review_text: str, cited_files: list[str],
                   page_counts: dict[str, int] | None = None,
                   reference_texts: dict[str, str] | None = None) -> bytes:
    page_counts = page_counts or {}
    reference_texts = reference_texts or {}
    document = Document()
    document.styles["Normal"].font.name = "Calibri"
    document.styles["Normal"].font.size = Pt(11)

    document.add_heading(title, level=0)
    info = document.add_paragraph()
    info.add_run(f"Project: {project_name}\nSaved: {created_at} UTC\n").italic = True
    note = document.add_paragraph()
    note.add_run("AI-assisted draft written from paper summaries with Gemini. "
                 "Every claim and citation must be checked against the original papers "
                 "before this text is used.").italic = True

    for block in re.split(r"\n\s*\n", review_text.strip()):
        lines = [line.strip() for line in block.strip().split("\n") if line.strip()]
        while lines:
            heading = HEADING.match(lines[0])
            if heading:
                level = min(len(heading.group(1)), 3)
                document.add_heading(heading.group(2).strip(), level=level)
                lines = lines[1:]
                continue
            # join lines up to the next heading into one paragraph
            end = next((i for i, line in enumerate(lines) if HEADING.match(line)), len(lines))
            body = document.add_paragraph()
            body.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_text(body, " ".join(lines[:end]))
            lines = lines[end:]

    document.add_heading("References", level=2)
    if cited_files:
        for name in cited_files:
            pages = page_counts.get(name)
            suffix = f" ({pages} pages)" if pages else ""
            document.add_paragraph(reference_texts.get(name) or f"{name}{suffix}", style="List Number")
        if any(name not in reference_texts for name in cited_files):
            document.add_paragraph(
                "Note: papers without saved details are listed by file name only. Add the "
                "authors, year, title and venue before submitting.").runs[0].italic = True
        else:
            document.add_paragraph(
                "Note: titles, authors and years were entered or confirmed by the user. "
                "The venue is not included.").runs[0].italic = True
    else:
        document.add_paragraph("No paper names were found in the review text.")

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()