"""Turns text into vectors and compares their meaning."""
from sentence_transformers import SentenceTransformer


def load_model(name: str) -> SentenceTransformer:
    return SentenceTransformer(name)


def rank(model, query: str, sentences: list[str]) -> list[tuple[float, str]]:
    vectors = model.encode([query] + sentences, normalize_embeddings=True)
    scores = vectors[1:] @ vectors[0]  # cosine similarity
    return sorted(zip(scores.tolist(), sentences), reverse=True)