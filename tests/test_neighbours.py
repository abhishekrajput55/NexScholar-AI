import gc
import tempfile
import unittest

import numpy as np

from modules.neighbours import add_continuations, split_id
from modules.vector_store import VectorStore


class FakeModel:
    """Same vector for every text: enough to test storage and lookup."""
    def encode(self, texts, normalize_embeddings=True):
        return np.ones((len(texts), 4)) / 2


def chunk(paper, page, index, text="t"):
    return {"chunk_id": f"{paper}_p{page}_c{index}", "paper_id": paper, "file_name": "a.pdf",
            "page_number": page, "text": text}


class NeighbourTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.store = VectorStore(self.folder.name)
        # page 1 has two chunks, page 2 has two chunks, page 3 has one chunk
        self.store.add_paper([chunk("1-x", 1, 1, "a"), chunk("1-x", 1, 2, "b"),
                              chunk("1-x", 2, 1, "c"), chunk("1-x", 2, 2, "d"),
                              chunk("1-x", 3, 1, "e")], FakeModel())

    def tearDown(self):
        del self.store
        gc.collect()
        self.folder.cleanup()

    def hit(self, page, index):
        return self.store.get_chunks([f"1-x_p{page}_c{index}"])[f"1-x_p{page}_c{index}"]

    def test_split_id(self):
        self.assertEqual(split_id("1-abc_p12_c3"), ("1-abc", 12, 3))
        self.assertIsNone(split_id("nonsense"))

    def test_last_chunk_of_a_page_gets_the_start_of_the_next_page(self):
        result = add_continuations([self.hit(1, 2)], self.store)
        self.assertEqual([h["chunk_id"] for h in result], ["1-x_p1_c2", "1-x_p2_c1"])
        self.assertTrue(result[1]["context"])
        self.assertEqual(result[1]["page_number"], 2)           # keeps its own page

    def test_chunk_in_the_middle_of_a_page_gets_nothing(self):
        result = add_continuations([self.hit(1, 1)], self.store)
        self.assertEqual(len(result), 1)

    def test_last_page_has_no_continuation(self):
        self.assertEqual(len(add_continuations([self.hit(3, 1)], self.store)), 1)

    def test_no_duplicates_when_the_next_chunk_is_already_a_hit(self):
        result = add_continuations([self.hit(1, 2), self.hit(2, 1)], self.store)
        self.assertEqual([h["chunk_id"] for h in result].count("1-x_p2_c1"), 1)

    def test_extra_passages_are_limited(self):
        result = add_continuations([self.hit(1, 2), self.hit(2, 2)], self.store, max_extra=1)
        self.assertEqual(len(result), 3)

    def test_empty_hits(self):
        self.assertEqual(add_continuations([], self.store), [])


if __name__ == "__main__":
    unittest.main()