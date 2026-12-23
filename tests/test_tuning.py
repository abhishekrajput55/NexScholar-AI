import unittest

import numpy as np

from tune_chunking import evaluate_setting


def fake_encode(texts):
    """Tiny bag-of-words vectors, so the test needs no model download."""
    vocab = ["adam", "optimizer", "heads", "layers", "cat", "dog"]
    out = []
    for text in texts:
        words = text.lower().split()
        vector = np.array([words.count(w) for w in vocab], dtype=float)
        norm = np.linalg.norm(vector)
        out.append(vector / norm if norm else vector)
    return np.array(out)


PAPERS = [{
    "doc_id": "d1", "file_name": "a.pdf", "page_count": 2,
    "pages": [{"page_number": 1, "text": "cat dog cat dog filler words here"},
              {"page_number": 2, "text": "we used the adam optimizer for training"}],
}]


class TuningTests(unittest.TestCase):
    def test_finds_the_right_page(self):
        questions = [{"id": "q1", "paper": "a.pdf", "question": "adam optimizer", "expected_pages": [2]}]
        result = evaluate_setting(PAPERS, questions, fake_encode, 5, 1, 3)
        self.assertEqual(result["hit_at_1"], 1)
        self.assertEqual(result["mrr"], 1.0)
        self.assertEqual(result["missed"], [])

    def test_reports_a_miss(self):
        questions = [{"id": "q9", "paper": "a.pdf", "question": "adam optimizer", "expected_pages": [1]}]
        result = evaluate_setting(PAPERS, questions, fake_encode, 5, 1, 1)
        self.assertEqual(result["hit_at_k"], 0)
        self.assertEqual(result["missed"], ["q9"])

    def test_smaller_chunks_make_more_chunks(self):
        questions = [{"id": "q1", "paper": "a.pdf", "question": "adam", "expected_pages": [2]}]
        small = evaluate_setting(PAPERS, questions, fake_encode, 3, 1, 3)["chunks"]
        large = evaluate_setting(PAPERS, questions, fake_encode, 8, 2, 3)["chunks"]
        self.assertGreater(small, large)


if __name__ == "__main__":
    unittest.main()