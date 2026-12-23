import unittest

from evaluate_retrieval import NO_EVIDENCE, evaluate, find_rank


class FakeStore:
    def search(self, question, model, top_k, paper_ids):
        return [{"file_name": "a.pdf", "page_number": 2}, {"file_name": "a.pdf", "page_number": 5}]


def fake_ask(llm, store, model, question, top_k, paper_ids):
    answer = NO_EVIDENCE if "France" in question or "wrong" in question else "It is 42 [1]."
    return {"answer": answer, "hits": store.search(question, model, top_k, paper_ids),
            "search_seconds": 0.01, "gemini_seconds": 1.5, "bad_citations": [7] if "bad" in question else []}


class EvaluationTests(unittest.TestCase):
    def test_find_rank(self):
        hits = FakeStore().search("", None, 5, [])
        self.assertEqual(find_rank(hits, "a.pdf", [5]), 2)
        self.assertIsNone(find_rank(hits, "b.pdf", [5]))
        self.assertIsNone(find_rank(hits, "a.pdf", [9]))

    def test_out_of_scope_questions_are_not_scored_as_retrieval(self):
        questions = [
            {"id": "q1", "paper": "a.pdf", "question": "ok?", "expected_pages": [2]},
            {"id": "q2", "paper": "a.pdf", "question": "missing?", "expected_pages": [9]},
            {"id": "q3", "paper": "", "question": "France?", "expected_pages": [], "should_refuse": True},
        ]
        rows, summary = evaluate(questions, FakeStore(), None, ["x"], 5)
        self.assertEqual(summary["scored"], 2)
        self.assertEqual(summary["errors"], 0)
        self.assertEqual(summary["hit_at_1"], 1)
        self.assertEqual(summary["hit_at_k"], 1)
        self.assertEqual(summary["mrr"], 0.5)

    def test_refusal_and_citation_counts(self):
        questions = [
            {"id": "q1", "paper": "a.pdf", "question": "ok?", "expected_pages": [2]},
            {"id": "q2", "paper": "a.pdf", "question": "wrong refusal", "expected_pages": [2]},
            {"id": "q3", "paper": "a.pdf", "question": "bad cite", "expected_pages": [2]},
            {"id": "q4", "paper": "", "question": "France?", "expected_pages": [], "should_refuse": True},
            {"id": "q5", "paper": "", "question": "answers anyway", "expected_pages": [], "should_refuse": True},
        ]
        rows, summary = evaluate(questions, FakeStore(), None, ["x"], 5, llm=object(), ask=fake_ask)
        self.assertEqual(summary["wrongly_refused"], 1)
        self.assertEqual(summary["out_of_scope"], 2)
        self.assertEqual(summary["correctly_refused"], 1)
        self.assertEqual(summary["answers_with_bad_citations"], 1)
        self.assertEqual(summary["mean_gemini_s"], 1.5)


if __name__ == "__main__":
    unittest.main()