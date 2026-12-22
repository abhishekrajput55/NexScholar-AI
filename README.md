# NexScholar AI

An Intelligent Research Paper Analysis, Literature Review and Knowledge Discovery Platform.

Upload research-paper PDFs, search them by meaning, chat with them and get answers with page citations, summaries, comparisons, research gaps, a literature review (Word export), an analytics dashboard and a project report.

Status: Day 21 of 60. Built step by step as a learning project.

## Features
- Projects: keep papers, chat history, summaries and reviews separate (SQLite)
- PDF upload with checks (size, valid PDF, password, scanned)
- Page-by-page text extraction, chunking with overlap, local embeddings, ChromaDB search
- Chat with papers (RAG) with page citations and a refusal when the papers lack evidence
- One-paper summary, multi-paper comparison table, research-gap analysis, literature review
- Word export of a review and of the whole project report
- Analytics dashboard (Pandas and Plotly)
- 43 automatic tests and a retrieval evaluation script

## Tech stack
Python 3.12, Streamlit, Google Gemini API, PyMuPDF, Sentence Transformers (all-MiniLM-L6-v2), ChromaDB, SQLite, Pandas, Plotly, python-docx.

## Setup (Windows, PowerShell)
1. Install Python 3.12.
2. Create the environment and install packages:

       py -3.12 -m venv .venv
       .\.venv\Scripts\python.exe -m pip install -r requirements.txt

3. Create your key file: copy `.env.example` to `.env`, then write your Gemini API key after `GEMINI_API_KEY=` and a model name after `GEMINI_MODEL=`. Get a key at Google AI Studio. Never share or commit `.env`.
4. Check the setup:

       .\.venv\Scripts\python.exe check_setup.py

5. Start the app:

       .\.venv\Scripts\python.exe -m streamlit run app.py

The first search downloads the embedding model once (needs internet).

## Tests
    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

Retrieval evaluation (12 hand-written questions on two papers, project id 3):

    .\.venv\Scripts\python.exe evaluate_retrieval.py --project 3

Measured result on our test set: Hit at 1 was 8 of 12, Hit at 5 was 11 of 12, MRR 0.778. This is a small test, not a benchmark.

## Security notes
- The API key lives only in `.env` (git-ignored); errors hide it.
- PDF text is treated as data: the prompt tells the model to ignore instructions inside passages, and AI output is cleaned of images, HTML and links before display.
- Uploads are limited to 20 MB and must be readable, unprotected PDFs with text.
- Tested with a fake paper containing injected instructions; the app answered normally. This reduces the risk but cannot remove it.

## Limitations
- Single local user, no login. Do not expose it on the public internet as it is.
- Free Gemini tier: Google may use the content for product improvement, so use public papers only.
- Scanned PDFs are rejected (no OCR).
- Answers are AI-generated and must be checked against the cited pages.
- PyMuPDF is licensed AGPL, which matters if you distribute the app.