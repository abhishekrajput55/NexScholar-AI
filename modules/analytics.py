"""Turns database and vector-store counts into tables and Plotly charts."""
import pandas as pd
import plotly.express as px


def chunk_counts(store) -> pd.DataFrame:
    """Chunks per paper, read from ChromaDB (paper ids start with '<project id>-')."""
    data = store.collection.get(include=["metadatas"])
    counts: dict[str, int] = {}
    for meta in data["metadatas"]:
        paper_id = meta["paper_id"]
        counts[paper_id] = counts.get(paper_id, 0) + 1
    return pd.DataFrame({"paper_id": list(counts), "chunks": list(counts.values())},
                        columns=["paper_id", "chunks"])


def totals(stats: pd.DataFrame, chunks: pd.DataFrame) -> dict[str, int]:
    return {
        "Projects": len(stats),
        "Papers": int(stats["papers"].sum()) if len(stats) else 0,
        "Pages": int(stats["pages"].sum()) if len(stats) else 0,
        "Chunks": int(chunks["chunks"].sum()) if len(chunks) else 0,
        "Summaries": int(stats["summaries"].sum()) if len(stats) else 0,
        "Reviews": int(stats["reviews"].sum()) if len(stats) else 0,
        "Questions": int(stats["questions"].sum()) if len(stats) else 0,
    }


def papers_chart(stats: pd.DataFrame):
    long = stats.melt(id_vars="project_title", value_vars=["papers", "summaries", "reviews"],
                      var_name="item", value_name="count")
    figure = px.bar(long, x="project_title", y="count", color="item", barmode="group",
                    labels={"project_title": "Project", "count": "Count", "item": ""})
    figure.update_layout(margin=dict(t=30, b=10))
    return figure


def questions_chart(per_day: pd.DataFrame):
    figure = px.bar(per_day, x="day", y="questions",
                    labels={"day": "Day (UTC)", "questions": "Questions asked"})
    figure.update_xaxes(type="category")
    figure.update_layout(margin=dict(t=30, b=10))
    return figure


def chunks_chart(per_paper: pd.DataFrame):
    figure = px.bar(per_paper, x="file_name", y="chunks",
                    labels={"file_name": "Paper", "chunks": "Chunks"})
    figure.update_layout(margin=dict(t=30, b=10))
    return figure