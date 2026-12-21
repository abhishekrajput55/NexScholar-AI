r"""Shows which pages of each saved paper contain a word or phrase.

Examples (stop the app first):
    .\.venv\Scripts\python.exe find_pages.py --project 3 "optimizer"
    .\.venv\Scripts\python.exe find_pages.py --project 3 "110M"
"""
import argparse
import sys

import config


def pages_with(collection, project_id: int, phrase: str) -> dict[str, list[int]]:
    """Map file name -> sorted page numbers whose saved text contains the phrase."""
    data = collection.get(include=["documents", "metadatas"])
    prefix = f"{project_id}-"
    found: dict[str, set[int]] = {}
    for text, meta in zip(data["documents"], data["metadatas"]):
        if meta["paper_id"].startswith(prefix) and phrase.lower() in text.lower():
            found.setdefault(meta["file_name"], set()).add(meta["page_number"])
    return {name: sorted(pages) for name, pages in sorted(found.items())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("phrase")
    parser.add_argument("--project", type=int, required=True)
    args = parser.parse_args()

    from modules.vector_store import VectorStore
    store = VectorStore(str(config.CHROMA_DIR))
    result = pages_with(store.collection, args.project, args.phrase)
    if not result:
        sys.exit(f'"{args.phrase}" was not found in project {args.project}.')
    for name, pages in result.items():
        print(f"{name}: pages {', '.join(str(p) for p in pages)}")


if __name__ == "__main__":
    main()