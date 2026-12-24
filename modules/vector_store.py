"""Saves chunk vectors in ChromaDB and searches them."""
import chromadb
from chromadb.config import Settings


class VectorStore:
    def __init__(self, path: str) -> None:
        client = chromadb.PersistentClient(
            path=path, settings=Settings(anonymized_telemetry=False))
        self.collection = client.get_or_create_collection(
            name="paper_chunks",
            configuration={"hnsw": {"space": "cosine"}},
            embedding_function=None,  # we create the vectors ourselves
        )

    def add_paper(self, chunks: list[dict], model) -> int:
        """Returns the number of chunks added (0 if already saved)."""
        paper_id = chunks[0]["paper_id"]
        saved = self.collection.get(where={"paper_id": paper_id})
        old = dict(zip(saved["ids"], saved["documents"]))
        new = {c["chunk_id"]: c["text"] for c in chunks}
        if old == new:
            return 0
        if old:
            self.collection.delete(ids=list(old))

        vectors = model.encode(list(new.values()), normalize_embeddings=True)
        self.collection.add(
            ids=list(new.keys()),
            documents=list(new.values()),
            embeddings=vectors.tolist(),
            metadatas=[{key: c[key] for key in
                        ("chunk_id", "paper_id", "file_name", "page_number")}
                       for c in chunks],
        )
        return len(new)

    def list_papers(self) -> dict[str, str]:
        metadatas = self.collection.get(include=["metadatas"])["metadatas"]
        return {m["paper_id"]: m["file_name"] for m in metadatas}

    def search(self, query: str, model, top_k: int,
               paper_ids: list[str] | None) -> list[dict]:
        """paper_ids=None searches every paper; an empty list finds nothing."""
        if paper_ids is not None and not paper_ids:
            return []
        vector = model.encode([query], normalize_embeddings=True)
        result = self.collection.query(
            query_embeddings=vector.tolist(),
            n_results=top_k,
            where={"paper_id": {"$in": paper_ids}} if paper_ids is not None else None,
        )
        return [
            {**meta, "text": text, "score": 1 - distance}
            for text, meta, distance in zip(
                result["documents"][0], result["metadatas"][0], result["distances"][0])
        ]

    def get_chunks(self, ids: list[str]) -> dict[str, dict]:
        """Chunks by id (ids that do not exist are simply missing from the result)."""
        result = self.collection.get(ids=ids, include=["documents", "metadatas"])
        return {chunk_id: {**meta, "text": text}
                for chunk_id, text, meta in zip(result["ids"], result["documents"], result["metadatas"])}

    def delete_papers(self, paper_ids: list[str]) -> None:
        if paper_ids:
            self.collection.delete(where={"paper_id": {"$in": paper_ids}})