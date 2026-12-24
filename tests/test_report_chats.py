import unittest
from io import BytesIO

from docx import Document

from modules.report_export import build_report, sources_line

PROJECT = {"project_title": "P", "description": ""}


def texts(data: bytes) -> list[str]:
    return [p.text for p in Document(BytesIO(data)).paragraphs]


class ReportChatTests(unittest.TestCase):
    def test_questions_answers_and_sources_appear_in_order(self):
        chats = [
            {"question": "First?", "answer": "Adam [1].",
             "sources": [{"number": 1, "file_name": "a.pdf", "page_number": 7}], "created_at": "x"},
            {"question": "Second?", "answer": "**Six** layers [2].", "sources": [], "created_at": "y"},
        ]
        lines = texts(build_report(PROJECT, [], {}, [], [], chats))
        self.assertIn("Q: First?", lines)
        self.assertIn("Sources: [1] a.pdf, page 7", lines)
        self.assertIn("Sources: none saved for this answer.", lines)
        self.assertLess(lines.index("Q: First?"), lines.index("Q: Second?"))
        self.assertIn("Six layers [2].", lines)                  # bold markers removed

    def test_each_section_heading_appears_once(self):
        chats = [{"question": "Q?", "answer": "A.", "sources": [], "created_at": "x"}]
        data = build_report(PROJECT, [], {}, [], [], chats)
        headings = [p.text for p in Document(BytesIO(data)).paragraphs if p.style.name == "Heading 1"]
        self.assertEqual(len(headings), len(set(headings)))

    def test_sections_are_numbered_without_a_gap(self):
        headings = [p.text for p in Document(BytesIO(build_report(PROJECT, [], {}, [], []))).paragraphs
                    if p.style.name == "Heading 1"]
        self.assertEqual([h.split(".")[0] for h in headings], ["1", "2", "3", "4", "5", "6", "7"])
        self.assertEqual(headings[5], "6. Questions and answers")
        self.assertEqual(headings[6], "7. References")

    def test_no_questions_gives_a_note(self):
        self.assertIn("No questions saved yet.", texts(build_report(PROJECT, [], {}, [], [])))
        self.assertIn("No questions saved yet.", texts(build_report(PROJECT, [], {}, [], [], [])))

    def test_sources_line(self):
        self.assertIn("[2] b.pdf, page 9", sources_line([{"number": 2, "file_name": "b.pdf", "page_number": 9}]))


if __name__ == "__main__":
    unittest.main()