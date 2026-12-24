r"""Measures how well search finds the right page, and how fast the answers are.

Run from the project folder (stop the app first):
    .\.venv\Scripts\python.exe evaluate_retrieval.py --project 3
    .\.venv\Scripts\python.exe evaluate_retrieval.py --project 3 --with-gemini

Questions with "should_refuse": true are out of scope. The right answer is the
refusal sentence, so they are not part of Hit@K and MRR.
With --with-gemini the full answers are also saved to evaluation/answers.md for a hand check.
"""
import argparse
import csv
import json
import statistics
import sys
import time
from pathlib import Path

import config

QUESTIONS_FILE = config.BASE_DIR / "evaluation" / "questions.json"
RESULTS_FILE = config.BASE_DIR / "evaluation" / "results.csv"
ANSWERS_FILE = config.BASE_DIR / "evaluation" / "answers.md"
NO_EVIDENCE = "The uploaded papers do not provide enough evidence to answer this."


def find_rank(hits: list[dict], paper_name: str, expected_pages: list[int]) -> int | None:
    """Position (1 = best) of the first hit from the right paper and page, or None."""
    for position, hit in enumerate(hits, start=1):
        if hit["file_name"] == paper_name and hit["page_number"] in expected_pages:
            return position
    return None


def evaluate(questions: list[dict], store, model, paper_ids: list[str], top_k: int,
             llm=None, ask=None, pause: float = 0.0) -> tuple[list[dict], dict]:
    """Run every question. Returns (one row per question, summary numbers)."""
    rows = []
    for item in questions:
        row = {"id": item["id"], "paper": item["paper"], "question": item["question"],
               "expected_pages": " ".join(str(p) for p in item["expected_pages"]),
               "rank": "", "found_pages": "", "search_seconds": "", "gemini_seconds": "",
               "bad_citations": "", "refused": "", "should_refuse": bool(item.get("should_refuse")),
               "answer": "", "full_answer": "", "error": ""}
        try:
            if llm is not None:
                result = ask(llm, store, model, item["question"], top_k, paper_ids)
                hits = result["hits"]
                row["search_seconds"] = round(result["search_seconds"], 3)
                row["gemini_seconds"] = round(result["gemini_seconds"], 2)
                row["bad_citations"] = len(result["bad_citations"])
                row["answer"] = result["answer"].replace("\n", " ")[:300]
                row["full_answer"] = result["answer"]
                row["refused"] = result["answer"].strip().startswith(NO_EVIDENCE)
            else:
                start = time.perf_counter()
                hits = store.search(item["question"], model, top_k, paper_ids)
                row["search_seconds"] = round(time.perf_counter() - start, 3)
            if not item.get("should_refuse"):
                ranked = [h for h in hits if not h.get("context")]      # continuations do not count
                rank = find_rank(ranked, item["paper"], item["expected_pages"])
                row["rank"] = rank if rank is not None else 0
            row["found_pages"] = " ".join(f"{h['file_name'][:12]}:p{h['page_number']}" for h in hits)
        except Exception as error:               # one bad question must not stop the run
            row["error"] = str(error)[:200]
        rows.append(row)
        if pause:
            time.sleep(pause)

    scored = [r for r in rows if not r["error"] and not r["should_refuse"]]
    out_of_scope = [r for r in rows if not r["error"] and r["should_refuse"]]
    ranks = [r["rank"] for r in scored]
    searches = [r["search_seconds"] for r in scored if r["search_seconds"] != ""]
    summary = {
        "questions": len(rows),
        "scored": len(scored),
        "errors": sum(1 for r in rows if r["error"]),
        "hit_at_1": sum(1 for r in ranks if r == 1),
        "hit_at_k": sum(1 for r in ranks if r >= 1),
        "mrr": round(sum(1 / r for r in ranks if r >= 1) / len(ranks), 3) if ranks else 0.0,
        "mean_search_s": round(statistics.mean(searches), 3) if searches else 0.0,
        "median_search_s": round(statistics.median(searches), 3) if searches else 0.0,
    }
    gemini = [r["gemini_seconds"] for r in scored + out_of_scope if r["gemini_seconds"] != ""]
    if gemini:
        summary["mean_gemini_s"] = round(statistics.mean(gemini), 2)
        summary["max_gemini_s"] = round(max(gemini), 2)
        summary["answers_with_bad_citations"] = sum(1 for r in scored + out_of_scope if r["bad_citations"])
        summary["wrongly_refused"] = sum(1 for r in scored if r["refused"])
        summary["out_of_scope"] = len(out_of_scope)
        summary["correctly_refused"] = sum(1 for r in out_of_scope if r["refused"])
    return rows, summary


def save_answers(rows: list[dict]) -> None:
    """Full answers in a readable file, so a person can grade them against the PDFs."""
    parts = ["# Answers to check by hand\n",
             "For each answer write: correct, partly correct or wrong.\n"]
    for row in rows:
        kind = "out of scope, should refuse" if row["should_refuse"] else f"expected pages {row['expected_pages']}"
        parts.append(f"\n## {row['id']} ({row['paper'] or 'no paper'}; {kind})\n")
        parts.append(f"**Question:** {row['question']}\n\n")
        parts.append(f"**Answer:** {row['full_answer'] or row['error'] or '(none)'}\n")
        parts.append(f"\nFound: {row['found_pages']}\n")
    ANSWERS_FILE.write_text("".join(parts), encoding="utf-8")


def print_summary(summary: dict, top_k: int) -> None:
    scored = summary["scored"] or 1
    print()
    print(f"Questions run: {summary['questions']}  (errors: {summary['errors']})")
    print(f"Hit@1 : {summary['hit_at_1']} of {summary['scored']} "
          f"({100 * summary['hit_at_1'] / scored:.0f}%)  right paper and page was the top result")
    print(f"Hit@{top_k} : {summary['hit_at_k']} of {summary['scored']} "
          f"({100 * summary['hit_at_k'] / scored:.0f}%)  right paper and page was in the top {top_k}")
    print(f"MRR   : {summary['mrr']}  (1.0 = always first, 0 = never found)")
    print(f"Search time: mean {summary['mean_search_s']} s, median {summary['median_search_s']} s")
    if "mean_gemini_s" in summary:
        print(f"Gemini time: mean {summary['mean_gemini_s']} s, slowest {summary['max_gemini_s']} s")
        print(f"Answers with a citation that points to no passage: "
              f"{summary['answers_with_bad_citations']} of {summary['scored'] + summary['out_of_scope']}")
        print(f"In-scope questions wrongly refused: {summary['wrongly_refused']} of {summary['scored']}")
        print(f"Out-of-scope questions correctly refused: "
              f"{summary['correctly_refused']} of {summary['out_of_scope']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", type=int, required=True, help="project id (the number before the dash in a chunk id)")
    parser.add_argument("--questions", default=str(QUESTIONS_FILE))
    parser.add_argument("--top-k", type=int, default=config.TOP_K)
    parser.add_argument("--no-expand", action="store_true",
                        help="do not add the continuation of passages cut off at a page end")
    parser.add_argument("--with-gemini", action="store_true",
                        help="also ask Gemini for each answer (uses your API quota)")
    args = parser.parse_args()

    from modules.embedding_manager import load_model
    from modules.vector_store import VectorStore

    questions = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    store = VectorStore(str(config.CHROMA_DIR))
    prefix = f"{args.project}-"
    papers = {pid: name for pid, name in store.list_papers().items() if pid.startswith(prefix)}
    if not papers:
        sys.exit(f"No papers found for project {args.project}. Check the number.")
    names = set(papers.values())
    missing = sorted({q["paper"] for q in questions if q["paper"]} - names)
    if missing:
        sys.exit(f"These papers are in the questions file but not in the project: {missing}")

    print("Loading the embedding model...")
    model = load_model(config.EMBEDDING_MODEL)
    store.search("warm up", model, 1, list(papers))      # keep model start-up out of the timings

    llm = ask = None
    if args.with_gemini:
        from modules.llm_client import GeminiClient
        from functools import partial

        from modules.rag_pipeline import ask as ask_with_expand
        ask = partial(ask_with_expand, expand=not args.no_expand)
        llm = GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL)

    rows, summary = evaluate(questions, store, model, list(papers), args.top_k,
                             llm=llm, ask=ask, pause=2.0 if llm else 0.0)
    RESULTS_FILE.parent.mkdir(exist_ok=True)
    with open(RESULTS_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=[k for k in rows[0] if k != "full_answer"],
                                extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    if llm is not None:
        save_answers(rows)
    for row in rows:
        if row["should_refuse"]:
            mark = "ERROR " + row["error"] if row["error"] else (
                "refused" if row["refused"] else ("ANSWERED" if llm else "n/a"))
            print(f"{row['id']:>4}  {mark:<10}  out of scope      {row['question'][:60]}")
            continue
        mark = "ERROR " + row["error"] if row["error"] else (
            f"rank {row['rank']}" if row["rank"] else "NOT FOUND")
        print(f"{row['id']:>4}  {mark:<10}  expected p{row['expected_pages']:<8} {row['question'][:60]}")
    print_summary(summary, args.top_k)
    print(f"\nFull table saved to {RESULTS_FILE}")


if __name__ == "__main__":
    main()