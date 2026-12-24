"""RAG: find passages, ask Gemini to answer from them, check the citations."""
import re
import time
from pathlib import Path
from modules.neighbours import add_continuations
from modules.llm_client import GeminiClient, LLMError
from modules.vector_store import VectorStore

PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "rag_prompt.txt"
NO_EVIDENCE = "The uploaded papers do not provide enough evidence to answer this."


def build_context(hits: list[dict]) -> str:
    return "\n\n".join(
        f"[{number}] ({hit['file_name']}, page {hit['page_number']})\n{hit['text']}"
        for number, hit in enumerate(hits, start=1)
    )


def cited_numbers(answer: str, total: int) -> tuple[list[int], list[int]]:
    """Returns (valid citations, citations that point to no passage)."""
    found = sorted({int(n) for n in re.findall(r"\[(\d+)\]", answer)})
    return [n for n in found if 1 <= n <= total], [n for n in found if not 1 <= n <= total]


def ask(llm: GeminiClient, store: VectorStore, model, question: str,
        top_k: int, paper_ids: list[str] | None, expand: bool = True) -> dict:
    if not question.strip():
        raise LLMError("Please type a question first.")
    start = time.perf_counter()
    hits = store.search(question, model, top_k, paper_ids)
    if expand and hits:
        hits = add_continuations(hits, store)       # may add the start of the next page
    search_seconds = time.perf_counter() - start
    
    if not hits:
        return {"answer": NO_EVIDENCE, "hits": [], "cited": [], "bad_citations": [],
                "search_seconds": search_seconds, "gemini_seconds": 0.0}

    prompt = (PROMPT_FILE.read_text(encoding="utf-8")
              .replace("{context}", build_context(hits))
              .replace("{question}", question.strip()))
    start = time.perf_counter()
    answer = llm.generate(prompt)
    gemini_seconds = time.perf_counter() - start
    cited, bad = cited_numbers(answer, len(hits))
    return {"answer": answer, "hits": hits, "cited": cited, "bad_citations": bad,
            "search_seconds": search_seconds, "gemini_seconds": gemini_seconds}


def cited_sources(result: dict) -> list[dict]:
    """The passages an answer actually cites: number, file name and page.
    Saved with the answer, so the numbers in [2] still mean something after a refresh."""
    return [{"number": number,
             "file_name": result["hits"][number - 1]["file_name"],
             "page_number": result["hits"][number - 1]["page_number"]}
            for number in result["cited"]]