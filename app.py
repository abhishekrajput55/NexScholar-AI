"""Day 1: the app shell with sidebar navigation and a placeholder dashboard."""
import streamlit as st

import config
from modules.llm_client import GeminiClient, LLMError
from modules.ai_summarizer import summarize
from modules.pdf_processor import PDFError, extract_pdf
from modules.text_chunker import chunk_paper
from modules.embedding_manager import load_model
from modules.vector_store import VectorStore
from modules.rag_pipeline import ask
from database.db_manager import Database, DatabaseError
# .\.venv\Scripts\python.exe -m streamlit run app.py

PAGES = [
    "Dashboard", "My Research Projects", "Upload Papers", "Paper Summarizer",
    "AI Research Chat", "Paper Comparison", "Research Gap Analysis",
    "Literature Review", "Research Analytics", "Settings",
]


def show_dashboard() -> None:
    st.subheader("Dashboard")
    labels = ["Papers uploaded", "Papers analyzed", "Projects",
              "Questions asked", "Reports generated"]
    for column, label in zip(st.columns(len(labels)), labels):
        column.metric(label, 0)
    st.info("No data yet. Paper upload arrives in Week 2.")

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
@st.cache_resource
def get_model():
    return load_model(config.EMBEDDING_MODEL)


@st.cache_resource
def get_store() -> VectorStore:
    return VectorStore(str(config.CHROMA_DIR))
@st.cache_resource
def get_db() -> Database:
    return Database(config.DB_PATH)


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
                st.success("Project created.")
            except DatabaseError as error:
                st.error(str(error))

    projects = db.list_projects()
    if not projects:
        st.info("No projects yet. Create your first one above.")
        return

    for project in projects:
        with st.expander(project["project_title"]):
            st.caption(f"Created: {project['created_at']}")
            new_title = st.text_input("Title", project["project_title"],
                                      key=f"title_{project['project_id']}")
            new_description = st.text_area("Description", project["description"],
                                           key=f"desc_{project['project_id']}")
            save, delete = st.columns(2)
            if save.button("Save changes", key=f"save_{project['project_id']}"):
                try:
                    db.update_project(project["project_id"], new_title, new_description)
                    st.toast("Saved.")
                    st.rerun()
                except DatabaseError as error:
                    st.error(str(error))
            sure = delete.checkbox("I am sure", key=f"sure_{project['project_id']}")
            if delete.button("Delete project", key=f"del_{project['project_id']}",
                             disabled=not sure):
                db.delete_project(project["project_id"])
                st.rerun()

def show_search() -> None:
    st.subheader("AI Research Chat")
    store = get_store()
    papers = store.list_papers()
    if not papers:
        st.info("Add a paper from the Upload Papers page first.")
        return

    chosen = st.multiselect("Ask about (empty means all papers)",
                            list(papers), format_func=papers.get)
    question = st.text_input("Your question")
    history = st.session_state.setdefault("chat", [])

    if st.button("Ask") and question.strip():
        try:
            llm = GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL)
            with st.spinner("Searching and writing the answer..."):
                result = ask(llm, store, get_model(), question,
                             config.TOP_K, chosen)
            history.insert(0, {"question": question, **result})
        except LLMError as error:
            st.error(str(error))

    for item in history:
        st.markdown(f"**Q: {item['question']}**")
        st.info(item["answer"])
        st.caption(f"Search: {item['search_seconds']:.1f}s | "
                   f"Gemini: {item['gemini_seconds']:.1f}s")
        if item["bad_citations"]:
            st.warning(f"Citation(s) {item['bad_citations']} point to no passage.")
        for number, hit in enumerate(item["hits"], start=1):
            used = "cited" if number in item["cited"] else "not cited"
            title = (f"[{number}] {hit['file_name']} | page {hit['page_number']} "
                     f"| score {hit['score']:.2f} | {used}")
            with st.expander(title):
                st.text(hit["text"])
def show_upload() -> None:
    st.subheader("Upload Papers")
    files = st.file_uploader("Choose PDF files", type="pdf", accept_multiple_files=True)
    papers = st.session_state.setdefault("papers", {})

    for file in files or []:
        try:
            paper = extract_pdf(file.name, file.getvalue(), config.MAX_PDF_MB)
            papers[paper["doc_id"]] = paper
        except PDFError as error:
            st.error(f"{file.name}: {error}")

    if not papers:
        st.info("No papers yet. Upload a PDF to begin.")
        return

    st.success(f"{len(papers)} paper(s) ready.")
    doc_id = st.selectbox("Paper", list(papers),
                          format_func=lambda key: papers[key]["file_name"])
    paper = papers[doc_id]
    st.write(f"Pages: {paper['page_count']}")
    if paper["empty_pages"]:
        st.warning(f"Little or no text on pages: {paper['empty_pages']}")
    number = st.number_input("Page", 1, paper["page_count"], 1, key=f"page_{doc_id}")
    with st.container(height=400):
        st.text(paper["pages"][number - 1]["text"])

    chunks = chunk_paper(paper, config.CHUNK_SIZE, config.CHUNK_OVERLAP)
    if chunks and st.button("Add this paper to search"):
        with st.spinner("Creating embeddings..."):
            added = get_store().add_paper(chunks, get_model())
        st.success(f"Added {added} chunks." if added else "Already added.")

    on_page = [c for c in chunks if c["page_number"] == number]
    st.write(f"Chunks in paper: {len(chunks)} | on this page: {len(on_page)}")
    for chunk in on_page:
        with st.expander(chunk["chunk_id"]):
            st.text(chunk["text"])
    
def main() -> None:
    st.set_page_config(page_title=config.APP_NAME, page_icon="📚", layout="wide")
    st.sidebar.title(f"📚 {config.APP_NAME}")
    page = st.sidebar.radio("Navigate", PAGES)

    st.title(config.APP_NAME)
    st.caption(config.APP_TAGLINE)

    if page == "Dashboard":
        show_dashboard()
    elif page == "About":
        st.write("An Intelligent Research Paper Analysis, Literature Review and Knowledge Discovery Platform")
    elif page == "My Research Projects":
        show_projects()
    elif page == "AI Research Chat":
        show_search()
    elif page == "Upload Papers":
        show_upload()
    elif page == "Paper Summarizer":
        show_summarizer()
    elif page == "Settings":
        show_settings()
    else:
        st.subheader(page)
        st.warning("Planned. Not built yet.")


if __name__ == "__main__":
    main()
