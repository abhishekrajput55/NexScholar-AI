import tempfile
import unittest
from io import BytesIO
from pathlib import Path

import pandas as pd
from docx import Document

from database.db_manager import Database, DatabaseError
from modules.analytics import chunk_counts, totals
from modules.docx_export import add_text, papers_cited, review_to_docx
from modules.report_export import build_report


class DatabaseFeatureTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.folder.name) / "test.db")
        self.a = self.db.create_project("A")
        self.b = self.db.create_project("B")
        self.paper = f"{self.a}-abc"
        self.db.add_paper(self.a, self.paper, "a.pdf", 3)

    def tearDown(self):
        self.folder.cleanup()

    def test_summary_is_saved_replaced_and_deleted_with_project(self):
        self.assertIsNone(self.db.get_summary(self.paper))
        self.db.save_summary(self.paper, "one", False, "m")
        self.db.save_summary(self.paper, "two", True, "m2")
        saved = self.db.get_summary(self.paper)
        self.assertEqual((saved["summary_text"], saved["was_shortened"]), ("two", 1))
        self.db.delete_project(self.a)
        self.assertIsNone(self.db.get_summary(self.paper))

    def test_summary_for_unknown_paper_is_rejected(self):
        with self.assertRaises(DatabaseError):
            self.db.save_summary("nope", "x", False, "m")

    def test_reviews_stay_inside_their_project_and_can_be_deleted(self):
        review_id = self.db.save_review(self.a, "R", "text")
        self.assertEqual(len(self.db.list_reviews(self.a)), 1)
        self.assertEqual(self.db.list_reviews(self.b), [])
        self.assertFalse(self.db.delete_review(review_id, self.b))
        self.assertTrue(self.db.delete_review(review_id, self.a))

    def test_empty_review_is_rejected(self):
        with self.assertRaises(DatabaseError):
            self.db.save_review(self.a, "", "text")
        with self.assertRaises(DatabaseError):
            self.db.save_review(self.a, "title", "  ")

    def test_analyses_filter_by_kind_and_reject_bad_input(self):
        self.db.save_analysis(self.a, "comparison", ["a.pdf", "b.pdf"], "c", "m")
        self.db.save_analysis(self.a, "gaps", ["a.pdf"], "g", "m")
        self.assertEqual(len(self.db.list_analyses(self.a)), 2)
        self.assertEqual(len(self.db.list_analyses(self.a, "gaps")), 1)
        self.assertEqual(self.db.list_analyses(self.b), [])
        with self.assertRaises(DatabaseError):
            self.db.save_analysis(self.a, "other", ["a.pdf"], "x", "m")
        with self.assertRaises(DatabaseError):
            self.db.save_analysis(self.a, "gaps", ["a.pdf"], "  ", "m")

    def test_project_stats_count_everything(self):
        self.db.save_summary(self.paper, "s", False, "m")
        self.db.save_review(self.a, "R", "text")
        self.db.add_chat(self.a, "q1", "a1")
        self.db.add_chat(self.a, "q2", "a2")
        self.db.add_chat(self.b, "q3", "a3")
        rows = {r["project_title"]: r for r in self.db.project_stats()}
        self.assertEqual((rows["A"]["papers"], rows["A"]["pages"], rows["A"]["summaries"],
                          rows["A"]["reviews"], rows["A"]["questions"]), (1, 3, 1, 1, 2))
        self.assertEqual(rows["B"]["questions"], 1)
        per_day = self.db.questions_per_day(self.a)
        self.assertEqual(per_day[0]["questions"], 2)


class AnalyticsTests(unittest.TestCase):
    def test_chunk_counts_group_by_paper(self):
        class Collection:
            def get(self, include):
                return {"metadatas": [{"paper_id": "1-x"}] * 3 + [{"paper_id": "1-y"}] * 2}

        class Store:
            collection = Collection()

        counts = chunk_counts(Store()).set_index("paper_id")["chunks"].to_dict()
        self.assertEqual(counts, {"1-x": 3, "1-y": 2})

    def test_totals_of_nothing_are_zero(self):
        stats = pd.DataFrame(columns=["project_title", "papers", "pages",
                                      "summaries", "reviews", "questions"])
        chunks = pd.DataFrame(columns=["paper_id", "chunks"])
        self.assertEqual(set(totals(stats, chunks).values()), {0})


class WordExportTests(unittest.TestCase):
    @staticmethod
    def paragraph_of(text):
        paragraph = Document().add_paragraph()
        add_text(paragraph, text)
        return paragraph

    def test_simple_formulas_become_plain_text_with_subscripts(self):
        paragraph = self.paragraph_of(r"$\text{BERT}_{\text{BASE}}$ has $L=12$ layers")
        self.assertEqual(paragraph.text, "BERTBASE has L=12 layers")
        self.assertTrue(any(run.font.subscript for run in paragraph.runs))

    def test_dollar_amounts_are_left_alone(self):
        text = "It costs $5 and $10 here, or $5.00 or $7.50 each."
        self.assertEqual(self.paragraph_of(text).text, text)

    def test_bold_and_code_marks_are_removed(self):
        paragraph = self.paragraph_of("a **bold** word and `[MASK]` here")
        self.assertEqual(paragraph.text, "a bold word and [MASK] here")

    def test_papers_cited_only_lists_papers_in_the_text(self):
        papers = {"1": "a.pdf", "2": "b.pdf"}
        self.assertEqual(papers_cited("see (a.pdf, p. 1)", papers), ["a.pdf"])

    def test_review_has_headings_and_references(self):
        data = review_to_docx("Title", "P", "2026", "## Intro\nText (a.pdf, p. 1).\n\n## End\nDone.",
                              ["a.pdf"], {"a.pdf": 3})
        styles = [(p.style.name, p.text) for p in Document(BytesIO(data)).paragraphs]
        self.assertIn(("Heading 2", "Intro"), styles)
        self.assertIn(("Heading 2", "References"), styles)

    def test_report_has_a_real_table_and_survives_an_empty_project(self):
        comparison = "| Aspect | a.pdf |\n| --- | --- |\n| Method | **x** |"
        papers = [{"paper_id": "1-a", "file_name": "a.pdf", "page_count": 3,
                   "processing_status": "embedded"}]
        analyses = [{"kind": "comparison", "paper_names": "a.pdf", "content": comparison,
                     "created_at": "2026-01-01"}]
        data = build_report({"project_title": "P", "description": ""}, papers, {}, analyses, [])
        document = Document(BytesIO(data))
        self.assertEqual(len(document.tables), 2)          # papers table + comparison table
        empty = build_report({"project_title": "Q", "description": ""}, [], {}, [], [])
        self.assertTrue(Document(BytesIO(empty)).paragraphs)


if __name__ == "__main__":
    unittest.main()