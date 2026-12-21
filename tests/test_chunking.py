import unittest

from modules.text_chunker import chunk_paper, split_words


class ChunkingTests(unittest.TestCase):
    def test_neighbours_share_words(self):
        self.assertEqual(split_words("a b c d e f g", 4, 1), ["a b c d", "d e f g"])

    def test_page_number_is_kept(self):
        paper = {"doc_id": "x", "file_name": "x.pdf", "pages": [
            {"page_number": 1, "text": ""},
            {"page_number": 2, "text": "hello world"},
        ]}
        chunks = chunk_paper(paper, 150, 30)
        self.assertEqual([c["page_number"] for c in chunks], [2])

    def test_bad_overlap_is_rejected(self):
        with self.assertRaises(ValueError):
            split_words("a b", 5, 5)


if __name__ == "__main__":
    unittest.main()