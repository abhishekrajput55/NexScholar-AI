PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    email         TEXT UNIQUE,
    password_hash TEXT,
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS research_projects (
    project_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    project_title TEXT NOT NULL CHECK (length(trim(project_title)) > 0),
    description   TEXT NOT NULL DEFAULT '',
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, project_title)
);

CREATE TABLE IF NOT EXISTS research_papers (
    paper_id          TEXT PRIMARY KEY,
    project_id        INTEGER NOT NULL REFERENCES research_projects(project_id) ON DELETE CASCADE,
    file_name         TEXT NOT NULL,
    file_path         TEXT,
    paper_title       TEXT,
    authors           TEXT,
    publication_year  INTEGER,
    page_count        INTEGER NOT NULL CHECK (page_count > 0),
    upload_date       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    processing_status TEXT NOT NULL DEFAULT 'uploaded'
        CHECK (processing_status IN ('uploaded', 'embedded', 'failed'))
);

CREATE TABLE IF NOT EXISTS paper_analysis (
    analysis_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_id         TEXT NOT NULL UNIQUE REFERENCES research_papers(paper_id) ON DELETE CASCADE,
    research_problem TEXT,
    objectives       TEXT,
    methodology      TEXT,
    algorithms       TEXT,
    datasets         TEXT,
    findings         TEXT,
    limitations      TEXT,
    future_scope     TEXT
);

CREATE TABLE IF NOT EXISTS chat_history (
    chat_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES research_projects(project_id) ON DELETE CASCADE,
    question   TEXT NOT NULL,
    answer     TEXT NOT NULL,
    sources    TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS literature_reviews (
    review_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id     INTEGER NOT NULL REFERENCES research_projects(project_id) ON DELETE CASCADE,
    review_title   TEXT NOT NULL,
    review_content TEXT NOT NULL,
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS paper_summaries (
    summary_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_id       TEXT NOT NULL UNIQUE REFERENCES research_papers(paper_id) ON DELETE CASCADE,
    summary_text   TEXT NOT NULL,
    was_shortened  INTEGER NOT NULL DEFAULT 0,
    model_name     TEXT,
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS project_analyses (
    analysis_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id   INTEGER NOT NULL REFERENCES research_projects(project_id) ON DELETE CASCADE,
    kind         TEXT NOT NULL CHECK (kind IN ('comparison', 'gaps')),
    paper_names  TEXT NOT NULL,
    content      TEXT NOT NULL,
    model_name   TEXT,
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_analyses_project ON project_analyses(project_id);
CREATE INDEX IF NOT EXISTS idx_projects_user ON research_projects(user_id);
CREATE INDEX IF NOT EXISTS idx_papers_project ON research_papers(project_id);
CREATE INDEX IF NOT EXISTS idx_chat_project ON chat_history(project_id);
CREATE INDEX IF NOT EXISTS idx_reviews_project ON literature_reviews(project_id);