"""NexScholar AI: Streamlit screens. Logic lives in modules/ and database/."""
import streamlit as st
from modules.access import require_password

# cd "C:\Users\ABHISHEK SINGH\Downloads\NexScholar-AI\NexScholar-AI"
# .\.venv\Scripts\python.exe -m streamlit run app.py
from modules.paper_info import reference_text, suggest_details
from modules.report_export import build_report
import pandas as pd
from modules.analytics import (chunk_counts, totals, papers_chart,
                               questions_chart, chunks_chart)
import re
from modules.docx_export import papers_cited, review_to_docx
from modules.literature_review import write_review
from modules.research_gaps import find_gaps
import config
import config
from modules.llm_client import LLMError
from modules.paper_summary import summarize_paper
from database.db_manager import Database, DatabaseError
from modules.ai_summarizer import summarize
from modules.embedding_manager import load_model
from modules.llm_client import GeminiClient, LLMError
from modules.pdf_processor import PDFError, extract_pdf
from modules.rag_pipeline import ask, cited_sources
from modules.text_chunker import chunk_paper
from modules.vector_store import VectorStore
from database.db_manager import Database, DatabaseError
from modules.paper_compare import compare_papers

PAGES = [
    "Dashboard", "My Research Projects", "Upload Papers", "Paper Summarizer",
    "AI Research Chat", "Paper Comparison", "Research Gap Analysis",
    "Literature Review", "Research Analytics", "Settings",
]


@st.cache_resource
def get_model():
    return load_model(config.EMBEDDING_MODEL)


@st.cache_resource
def get_store() -> VectorStore:
    return VectorStore(str(config.CHROMA_DIR))


@st.cache_resource
def get_db() -> Database:
    return Database(config.DB_PATH)


def pick_project() -> int | None:
    """Sidebar menu that decides which project every page works in."""
    projects = get_db().list_projects()
    if not projects:
        st.sidebar.info("No project yet. Create one first.")
        return None
    names = {p["project_id"]: p["project_title"] for p in projects}
    if st.session_state.get("current_project") not in names:
        st.session_state.pop("current_project", None)
    return st.sidebar.selectbox("Current project", list(names),
                                format_func=names.get, key="current_project")


STAT_COLUMNS = ["project_id", "project_title", "papers", "pages",
                "summaries", "reviews", "questions"]


def show_dashboard() -> None:
    st.subheader("Dashboard")
    stats = pd.DataFrame(get_db().project_stats(), columns=STAT_COLUMNS)
    if stats.empty:
        st.info("No projects yet. Create one in My Research Projects.")
        return
    numbers = totals(stats, chunk_counts(get_store()))
    labels = list(numbers)
    for row in (labels[:4], labels[4:]):
        for column, label in zip(st.columns(4), row):
            column.metric(label, numbers[label])

    st.markdown("#### Projects")
    st.dataframe(stats.drop(columns="project_id").rename(columns={
        "project_title": "Project", "papers": "Papers", "pages": "Pages",
        "summaries": "Summaries", "reviews": "Reviews", "questions": "Questions"}),
        hide_index=True, use_container_width=True)
    st.markdown("#### Papers, summaries and reviews per project")
    st.plotly_chart(papers_chart(stats), use_container_width=True)


def show_settings() -> None:
    st.subheader("Settings")
    st.write(f"Model: `{config.GEMINI_MODEL}`")
    prompt = st.text_input("Test question", "Explain RAG in two simple lines.")
    if st.button("Ask Gemini"):
        try:
            llm = GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL)
            with st.spinner("Thinking..."):
                answer = llm.generate(prompt)
            st.success(answer)
        except LLMError as error:
            st.error(str(error))


def show_summarizer() -> None:
    st.subheader("Paper Summarizer")
    text = st.text_area("Paste an abstract or a section of a paper", height=250)
    if st.button("Summarize"):
        try:
            llm = GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL)
            with st.spinner("Reading..."):
                result = summarize(llm, text)
            st.markdown(result)
            st.caption("AI-generated draft. Check it against the paper.")
        except LLMError as error:
            st.error(str(error))


def show_projects() -> None:
    st.subheader("My Research Projects")
    db = get_db()

    with st.form("new_project", clear_on_submit=True):
        title = st.text_input("Project title", max_chars=100,
                              placeholder="AI in Healthcare")
        description = st.text_area("Description (optional)")
        if st.form_submit_button("Create project"):
            try:
                db.create_project(title, description)
                st.toast("Project created.")
                st.rerun()
            except DatabaseError as error:
                st.error(str(error))

    projects = db.list_projects()
    if not projects:
        st.info("No projects yet. Create your first one above.")
        return

    for project in projects:
        pid = project["project_id"]
        with st.expander(project["project_title"]):
            st.caption(f"Created (UTC): {project['created_at']} | "
                       f"Papers: {len(db.list_papers(pid))}")
            new_title = st.text_input("Title", project["project_title"], key=f"title_{pid}")
            new_description = st.text_area("Description", project["description"],
                                           key=f"desc_{pid}")
            save, delete = st.columns(2)
            if save.button("Save changes", key=f"save_{pid}"):
                try:
                    db.update_project(pid, new_title, new_description)
                    st.toast("Saved.")
                    st.rerun()
                except DatabaseError as error:
                    st.error(str(error))
            sure = delete.checkbox("I am sure", key=f"sure_{pid}")
            if delete.button("Delete project", key=f"del_{pid}", disabled=not sure):
                try:
                    paper_ids = [p["paper_id"] for p in db.list_papers(pid)]
                    get_store().delete_papers(paper_ids)   # vectors first
                    db.delete_project(pid)                 # then the records
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not delete the project: {error}")


def show_upload(project_id: int | None) -> None:
    st.subheader("Upload Papers")
    if project_id is None:
        st.info("Create a project on 'My Research Projects' first.")
        return
    db = get_db()

    files = st.file_uploader("Choose PDF files", type="pdf", accept_multiple_files=True)
    papers = st.session_state.setdefault("papers", {})
    for file in files or []:
        try:
            paper = extract_pdf(file.name, file.getvalue(), config.MAX_PDF_MB)
            paper["doc_id"] = f"{project_id}-{paper['doc_id']}"   # unique per project
            paper["project_id"] = project_id
            papers[paper["doc_id"]] = paper
        except PDFError as error:
            st.error(f"{file.name}: {error}")

    saved = db.list_papers(project_id)
    if saved:
        with st.expander(f"Saved papers in this project ({len(saved)})"):
            for item in saved:
                st.write(f"{item['file_name']} | {item['page_count']} pages | "
                         f"{item['processing_status']}")

    mine = {key: value for key, value in papers.items()
            if value["project_id"] == project_id}
    if not mine:
        st.info("Upload a PDF to add it to this project.")
        return

    doc_id = st.selectbox("Paper", list(mine),
                          format_func=lambda key: mine[key]["file_name"])
    paper = mine[doc_id]
    st.write(f"Pages: {paper['page_count']}")
    if paper["empty_pages"]:
        st.warning(f"Little or no text on pages: {paper['empty_pages']}")
    number = st.number_input("Page", 1, paper["page_count"], 1, key=f"page_{doc_id}")
    with st.container(height=400):
        st.text(paper["pages"][number - 1]["text"])

    chunks = chunk_paper(paper, config.CHUNK_SIZE, config.CHUNK_OVERLAP)
    on_page = [c for c in chunks if c["page_number"] == number]
    st.write(f"Chunks in paper: {len(chunks)} | on this page: {len(on_page)}")
    if chunks and st.button("Add this paper to the project"):
        try:
            with st.spinner("Creating embeddings..."):
                added = get_store().add_paper(chunks, get_model())
                db.add_paper(project_id, doc_id, paper["file_name"], paper["page_count"])
            st.success(f"Added {added} chunks." if added else "Already added.")
        except DatabaseError as error:
            st.error(str(error))

    for chunk in on_page:
        with st.expander(chunk["chunk_id"]):
            st.text(chunk["text"])

def show_paper_details(project_id: int | None) -> None:
    """Title, authors and year of each paper. The AI only suggests; the person checks and saves."""
    if project_id is None:
        return
    db = get_db()
    papers = db.list_papers(project_id)
    if not papers:
        return
    st.subheader("Paper details")
    st.caption("Used in the reference lists of your Word files. The AI reads only the first page "
               "and can be wrong, so check every field before you save.")
    for paper in papers:
        pid = paper["paper_id"]
        keys = {name: f"{name}_{pid}" for name in ("title", "authors", "year")}
        st.session_state.setdefault(keys["title"], paper["paper_title"] or "")
        st.session_state.setdefault(keys["authors"], paper["authors"] or "")
        st.session_state.setdefault(keys["year"], str(paper["publication_year"] or ""))
        mark = " (saved)" if paper["paper_title"] else ""
        with st.expander(f"{paper['file_name']}{mark}"):
            if st.button("Suggest with AI", key=f"suggest_{pid}"):
                try:
                    llm = GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL)
                    with st.spinner("Reading the first page..."):
                        found = suggest_details(llm, get_store(), pid)
                    if not (found["title"] or found["authors"] or found["year"]):
                        st.warning("The AI found nothing it could be sure of. Type the details yourself.")
                    else:
                        st.session_state[keys["title"]] = found["title"]
                        st.session_state[keys["authors"]] = found["authors"]
                        st.session_state[keys["year"]] = str(found["year"] or "")
                except LLMError as error:
                    st.error(str(error))
            st.text_input("Title", key=keys["title"])
            st.text_input("Authors", key=keys["authors"])
            st.text_input("Year", key=keys["year"])
            if st.button("Save details", key=f"save_{pid}"):
                year_text = st.session_state[keys["year"]].strip()
                try:
                    year = int(year_text) if year_text else None
                except ValueError:
                    st.error("The year must be a number, for example 2017.")
                    continue
                try:
                    db.save_paper_details(pid, st.session_state[keys["title"]],
                                          st.session_state[keys["authors"]], year)
                    st.success("Saved.")
                except DatabaseError as error:
                    st.error(str(error))

def show_search(project_id: int | None) -> None:
    st.subheader("AI Research Chat")
    if project_id is None:
        st.info("Create a project on 'My Research Projects' first.")
        return
    db, store = get_db(), get_store()
    papers = {p["paper_id"]: p["file_name"] for p in db.list_papers(project_id)}
    if not papers:
        st.info("This project has no papers yet. Add one on the Upload Papers page.")
        return

    chosen = st.multiselect("Ask about (empty means all papers in this project)",
                            list(papers), format_func=papers.get)
    question = st.text_input("Your question")
    history = st.session_state.setdefault("chat", [])

    if st.button("Ask") and question.strip():
        try:
            llm = GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL)
            with st.spinner("Searching and writing the answer..."):
                result = ask(llm, store, get_model(), question,
                             config.TOP_K, chosen or list(papers))
            db.add_chat(project_id, question, result["answer"], cited_sources(result))
            history.insert(0, {"project_id": project_id, "question": question, **result})
        except (LLMError, DatabaseError) as error:
            st.error(str(error))

    for item in [h for h in history if h["project_id"] == project_id]:
        st.markdown(f"**Q: {item['question']}**")
        st.info(item["answer"])
        st.caption("AI-generated from the passages below. Check the evidence.")
        st.caption(f"Search: {item['search_seconds']:.1f}s | "
                   f"Gemini: {item['gemini_seconds']:.1f}s")
        if item["bad_citations"]:
            st.warning(f"Citation(s) {item['bad_citations']} point to no passage.")
        for number, hit in enumerate(item["hits"], start=1):
            used = "cited" if number in item["cited"] else "not cited"
            how = "continuation" if hit.get("context") else f"score {hit['score']:.2f}"
            title = (f"[{number}] {hit['file_name']} | page {hit['page_number']} "
                     f"| {how} | {used}")
            with st.expander(title):
                st.text(hit["text"])

    saved = db.list_chat(project_id)
    if saved:
        with st.expander(f"Saved question history ({len(saved)})"):
            for row in saved:
                st.markdown(f"**Q: {row['question']}**  \n{row['answer']}")
                if row["sources"]:
                    st.caption("Sources: " + "; ".join(
                        f"[{s['number']}] {s['file_name']}, page {s['page_number']}"
                        for s in row["sources"]))
                st.divider()

def show_paper_summary(project_id: int) -> None:
    st.subheader("Summarize a saved paper")
    prefix = f"{project_id}-"
    papers = {pid: name for pid, name in get_store().list_papers().items()
              if pid.startswith(prefix)}
    if not papers:
        st.info("Save a paper to this project first.")
        return
    chosen = st.selectbox("Paper", list(papers), format_func=lambda pid: papers[pid],
                          key="summary_paper")
    saved = get_db().get_summary(chosen)

    label = "Summarize again" if saved else "Summarize this paper"
    if st.button(label):
        try:
            with st.spinner("Reading the paper and writing the summary..."):
                llm = GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL)
                summary, shortened = summarize_paper(llm, get_store(), chosen)
            get_db().save_summary(chosen, summary, shortened, config.GEMINI_MODEL)
            saved = get_db().get_summary(chosen)
        except (LLMError, DatabaseError) as error:
            st.error(str(error))

    if saved:
        if saved["was_shortened"]:
            st.warning("This paper is long, so only its first part was summarized.")
        st.markdown(saved["summary_text"])
        st.caption(f"Saved {saved['created_at']} UTC | model: {saved['model_name']} | "
                   "AI-written summary. Check important facts against the PDF.")
def show_saved_analyses(project_id: int, kind: str, heading: str, warning: str) -> None:
    st.markdown(f"### {heading}")
    items = get_db().list_analyses(project_id, kind)
    if not items:
        st.caption("Nothing saved yet.")
    for item in items:
        with st.expander(f"{item['paper_names']}  |  {item['created_at']} UTC"):
            st.markdown(item["content"])
            st.caption(warning)
            if st.button("Delete this result", key=f"del_analysis_{item['analysis_id']}"):
                get_db().delete_analysis(item["analysis_id"], project_id)
                st.rerun()


def show_comparison(project_id: int) -> None:
    st.subheader("Paper Comparison")
    prefix = f"{project_id}-"
    papers = {pid: name for pid, name in get_store().list_papers().items()
              if pid.startswith(prefix)}
    if len(papers) < 2:
        st.info("Save at least 2 papers in this project to compare them.")
    else:
        chosen = st.multiselect("Choose 2 to 4 papers", list(papers),
                                format_func=lambda pid: papers[pid], key="compare_papers")
        if st.button("Compare these papers"):
            if not 2 <= len(chosen) <= 4:
                st.warning("Please choose between 2 and 4 papers.")
            else:
                try:
                    with st.spinner("Preparing summaries and comparing..."):
                        llm = GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL)
                        result = compare_papers(llm, get_store(), get_db(),
                                                {pid: papers[pid] for pid in chosen},
                                                config.GEMINI_MODEL)
                    get_db().save_analysis(project_id, "comparison",
                                           [papers[pid] for pid in chosen],
                                           result, config.GEMINI_MODEL)
                    st.toast("Comparison saved.")
                    st.rerun()
                except (LLMError, DatabaseError) as error:
                    st.error(str(error))
    show_saved_analyses(project_id, "comparison", "Saved comparisons",
                        "AI-written comparison based on saved summaries. "
                        "Check important facts against the PDFs.")


def show_gap_analysis(project_id: int) -> None:
    st.subheader("Research Gap Analysis")
    prefix = f"{project_id}-"
    papers = {pid: name for pid, name in get_store().list_papers().items()
              if pid.startswith(prefix)}
    if not papers:
        st.info("Save at least 1 paper in this project first.")
    else:
        chosen = st.multiselect("Choose 1 to 5 papers", list(papers),
                                format_func=lambda pid: papers[pid], key="gap_papers")
        if st.button("Find research gaps"):
            if not 1 <= len(chosen) <= 5:
                st.warning("Please choose between 1 and 5 papers.")
            else:
                try:
                    with st.spinner("Preparing summaries and looking for gaps..."):
                        llm = GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL)
                        result = find_gaps(llm, get_store(), get_db(),
                                           {pid: papers[pid] for pid in chosen},
                                           config.GEMINI_MODEL)
                    get_db().save_analysis(project_id, "gaps",
                                           [papers[pid] for pid in chosen],
                                           result, config.GEMINI_MODEL)
                    st.toast("Gap analysis saved.")
                    st.rerun()
                except (LLMError, DatabaseError) as error:
                    st.error(str(error))
    show_saved_analyses(project_id, "gaps", "Saved gap analyses",
                        "The gaps are the AI's interpretation of the summaries, not facts "
                        "from the papers. Check them against the PDFs and the wider "
                        "literature before using them.")
def show_literature_review(project_id: int) -> None:
    st.subheader("Literature Review")
    project = get_db().get_project(project_id)
    prefix = f"{project_id}-"
    papers = {pid: name for pid, name in get_store().list_papers().items()
              if pid.startswith(prefix)}
    if len(papers) < 2:
        st.info("Save at least 2 papers in this project to write a review.")
    else:
        chosen = st.multiselect("Choose 2 to 5 papers", list(papers),
                                format_func=lambda pid: papers[pid], key="review_papers")
        title = st.text_input("Review title",
                              value=f"Literature review: {project['project_title']}",
                              key=f"review_title_{project_id}")
        if st.button("Write literature review"):
            if not 2 <= len(chosen) <= 5:
                st.warning("Please choose between 2 and 5 papers.")
            else:
                try:
                    with st.spinner("Preparing summaries and writing the review..."):
                        llm = GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL)
                        text = write_review(llm, get_store(), get_db(),
                                            {pid: papers[pid] for pid in chosen},
                                            config.GEMINI_MODEL)
                    get_db().save_review(project_id, title, text)
                    st.toast("Review saved.")
                    st.rerun()
                except (LLMError, DatabaseError) as error:
                    st.error(str(error))

    reviews = get_db().list_reviews(project_id)
    page_counts = {p["file_name"]: p["page_count"]
                   for p in get_db().list_papers(project_id)}
    st.markdown("### Saved reviews in this project")
    if not reviews:
        st.caption("No reviews yet.")
    for review in reviews:
        with st.expander(f"{review['review_title']}  |  {review['created_at']} UTC"):
            st.markdown(review["review_content"])
            st.caption("AI-written draft based on saved summaries. Check every claim "
                       "and citation against the PDFs before submitting it.")
            cited = papers_cited(review["review_content"], papers)
            file_bytes = review_to_docx(review["review_title"], project["project_title"],
                                        review["created_at"], review["review_content"],
                                        cited, page_counts,
                                        reference_texts={p["file_name"]: reference_text(p)
                                                         for p in get_db().list_papers(project_id)
                                                         if p["paper_title"]})
            safe_name = re.sub(r"[^A-Za-z0-9]+", "_", review["review_title"]).strip("_") or "review"
            st.download_button(
                "Download as Word", data=file_bytes, file_name=f"{safe_name}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                key=f"dl_review_{review['review_id']}")
            if st.button("Delete this review", key=f"del_review_{review['review_id']}"):
                get_db().delete_review(review["review_id"], project_id)
                st.rerun()
def show_analytics(project_id: int) -> None:
    st.subheader("Research Analytics")
    project = get_db().get_project(project_id)
    st.caption(f"Current project: {project['project_title']}")

    papers = pd.DataFrame(get_db().list_papers(project_id),
                          columns=["paper_id", "file_name", "page_count",
                                   "processing_status", "upload_date"])
    if papers.empty:
        st.info("This project has no papers yet, so there is nothing to chart.")
    else:
        per_paper = chunk_counts(get_store()).merge(
            papers[["paper_id", "file_name"]], on="paper_id")
        st.markdown("#### Chunks per paper")
        st.plotly_chart(chunks_chart(per_paper), use_container_width=True)
        st.dataframe(papers[["file_name", "page_count", "processing_status"]].rename(
            columns={"file_name": "Paper", "page_count": "Pages",
                     "processing_status": "Status"}),
            hide_index=True, use_container_width=True)

    per_day = pd.DataFrame(get_db().questions_per_day(project_id),
                           columns=["day", "questions"])
    st.markdown("#### Questions asked per day")
    if per_day.empty:
        st.info("No questions asked in this project yet.")
    else:
        st.plotly_chart(questions_chart(per_day), use_container_width=True)
        st.caption("Days are in UTC.")

    st.markdown("#### Project report")
    paper_rows = get_db().list_papers(project_id)
    summary_texts = {}
    for row in paper_rows:
        saved = get_db().get_summary(row["paper_id"])
        if saved:
            summary_texts[row["paper_id"]] = saved["summary_text"]
    report_bytes = build_report(project, paper_rows, summary_texts,
                                get_db().list_analyses(project_id),
                                get_db().list_reviews(project_id), chats=list(reversed(get_db().list_chat(project_id, limit=500))))
    st.download_button(
        "Download project report (Word)", data=report_bytes,
        file_name="project_report.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        key=f"report_{project_id}")
    st.caption("Includes papers, saved summaries, comparisons, gap analyses, "
               "literature reviews, saved questions with their sources and references.")
def main() -> None:
    st.set_page_config(page_title=config.APP_NAME, page_icon="📚", layout="wide")
    if not require_password(config.APP_PASSWORD):
        st.stop()
    st.sidebar.title(f"📚 {config.APP_NAME}")
    page = st.sidebar.radio("Navigate", PAGES)
    project_id = pick_project()

    st.title(config.APP_NAME)
    st.caption(config.APP_TAGLINE)

    if page == "Dashboard":
        show_dashboard()
    elif page == "My Research Projects":
        show_projects()
    elif page == "Upload Papers":
        show_upload(project_id)
        show_paper_summary(project_id)
        show_paper_details(project_id)
    elif page == "AI Research Chat":
        show_search(project_id)
    elif page == "Paper Summarizer":
        show_summarizer()
    elif page == "Settings":
        show_settings()
    elif page == "Paper Comparison":
        show_comparison(project_id)
    elif page == "Research Gap Analysis":
        show_gap_analysis(project_id)
    elif page == "Literature Review":
        show_literature_review(project_id)
    elif page == "Research Analytics":
        show_analytics(project_id)
    else:
        st.subheader(page)
        st.warning("Planned. Not built yet.")


if __name__ == "__main__":
    main()