import unittest

from modules.rag_pipeline import build_context, cited_numbers


class RagTests(unittest.TestCase):
    def test_context_has_numbers_file_and_page(self):
        hits = [{"file_name": "a.pdf", "page_number": 7, "text": "hello"}]
        self.assertIn("[1] (a.pdf, page 7)\nhello", build_context(hits))

    def test_citation_check_finds_bad_numbers(self):
        self.assertEqual(cited_numbers("A [1][2]. B [9].", 3), ([1, 2], [9]))


if __name__ == "__main__":
    unittest.main()