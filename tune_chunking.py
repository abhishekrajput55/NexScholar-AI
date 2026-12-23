r"""Tries different chunk sizes and shows which one finds the right page most often.

It does NOT touch your database or ChromaDB. It reads the PDFs again, cuts them
with each setting, searches in memory and scores the same questions as
evaluate_retrieval.py (out-of-scope questions are skipped).

Run (stop the app first):
    .\.venv\Scripts\python.exe tune_chunking.py --pdf-dir "C:\path\to\folder\with\the\two\pdfs"
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

import numpy as np

import config
from evaluate_retrieval import find_rank
from modules.pdf_processor import extract_pdf
from modules.text_chunker import chunk_paper

SETTINGS = [(100, 20), (150, 30), (200, 40), (250, 50), (300, 60)]   # (words, overlap)


def load_papers(pdf_dir: Path, names: set[str]) -> list[dict]:
    papers = []
    for name in sorted(names):
        path = pdf_dir / name
        if not path.exists():
            sys.exit(f"Missing PDF: {path}")
        papers.append(extract_pdf(name, path.read_bytes(), config.MAX_PDF_MB))
    return papers


def evaluate_setting(papers: list[dict], questions: list[dict], encode,
                     size: int, overlap: int, top_k: int) -> dict:
    """encode(list of texts) -> array of normalised vectors."""
    chunks = [c for paper in papers for c in chunk_paper(paper, size, overlap)]
    vectors = np.asarray(encode([c["text"] for c in chunks]))
    ranks = []
    for item in questions:
        query = np.asarray(encode([item["question"]]))[0]
        order = np.argsort(-(vectors @ query))[:top_k]
        hits = [chunks[i] for i in order]
        rank = find_rank(hits, item["paper"], item["expected_pages"])
        ranks.append(rank or 0)
    words = [len(c["text"].split()) for c in chunks]
    return {
        "size": size, "overlap": overlap, "chunks": len(chunks),
        "mean_words": round(statistics.mean(words), 1),
        "hit_at_1": sum(1 for r in ranks if r == 1),
        "hit_at_k": sum(1 for r in ranks if r >= 1),
        "mrr": round(sum(1 / r for r in ranks if r >= 1) / len(ranks), 3),
        "missed": [q["id"] for q, r in zip(questions, ranks) if r == 0],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pdf-dir", required=True, help="folder that holds the PDFs named in questions.json")
    parser.add_argument("--questions", default=str(config.BASE_DIR / "evaluation" / "questions.json"))
    parser.add_argument("--top-k", type=int, default=config.TOP_K)
    args = parser.parse_args()

    questions = [q for q in json.loads(Path(args.questions).read_text(encoding="utf-8"))
                 if not q.get("should_refuse")]
    papers = load_papers(Path(args.pdf_dir), {q["paper"] for q in questions})

    from modules.embedding_manager import load_model
    print("Loading the embedding model...")
    model = load_model(config.EMBEDDING_MODEL)

    def encode(texts):
        return model.encode(texts, normalize_embeddings=True, show_progress_bar=False)

    print(f"{len(questions)} questions, top {args.top_k}\n")
    print(f"{'words':>5} {'overlap':>7} {'chunks':>6} {'avg words':>9} {'Hit@1':>6} {'Hit@'+str(args.top_k):>6} {'MRR':>6}  missed")
    for size, overlap in SETTINGS:
        r = evaluate_setting(papers, questions, encode, size, overlap, args.top_k)
        mark = "  <- current" if (size, overlap) == (config.CHUNK_SIZE, config.CHUNK_OVERLAP) else ""
        print(f"{r['size']:>5} {r['overlap']:>7} {r['chunks']:>6} {r['mean_words']:>9} "
              f"{r['hit_at_1']:>6} {r['hit_at_k']:>6} {r['mrr']:>6}  {' '.join(r['missed']) or '-'}{mark}")
    print("\nA better setting must also keep answers correct. Check it with the Gemini run before you change config.py.")


if __name__ == "__main__":
    main()