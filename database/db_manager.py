"""All SQLite work happens here. The rest of the app never writes SQL."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path

SCHEMA_FILE = Path(__file__).resolve().parent / "schema.sql"
LOCAL_USER_ID = 1


class DatabaseError(Exception):
    """A readable error for the screen."""


class Database:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with closing(self._connect()) as connection, connection:
                connection.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
                connection.execute(
                    "INSERT OR IGNORE INTO users (user_id, name) VALUES (?, ?)",
                    (LOCAL_USER_ID, "Local user"),
                )
                self._upgrade(connection)
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not set up the database: {error}") from error

    @staticmethod
    def _upgrade(connection: sqlite3.Connection) -> None:
        """Adds columns that older database files do not have yet (keeps the data)."""
        columns = [row[1] for row in connection.execute("PRAGMA table_info(chat_history)")]
        if "sources" not in columns:
            connection.execute("ALTER TABLE chat_history ADD COLUMN sources TEXT NOT NULL DEFAULT '[]'")

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _run(self, sql: str, params: tuple = (), fetch: bool = False):
        try:
            with closing(self._connect()) as connection, connection:   # commit or roll back, then close
                cursor = connection.execute(sql, params)
                return [dict(row) for row in cursor.fetchall()] if fetch else cursor
        except sqlite3.IntegrityError as error:
            raise DatabaseError("That title is already used, or the data is invalid.") from error
        except sqlite3.Error as error:
            raise DatabaseError(f"Database error: {error}") from error

    @staticmethod
    def _check_title(title: str) -> str:
        title = title.strip()
        if not title:
            raise DatabaseError("Please enter a project title.")
        if len(title) > 100:
            raise DatabaseError("The title must be 100 characters or fewer.")
        return title

    def create_project(self, title: str, description: str = "") -> int:
        cursor = self._run(
            "INSERT INTO research_projects (user_id, project_title, description) "
            "VALUES (?, ?, ?)",
            (LOCAL_USER_ID, self._check_title(title), description.strip()))
        return cursor.lastrowid

    def list_projects(self) -> list[dict]:
        return self._run(
            "SELECT project_id, project_title, description, created_at "
            "FROM research_projects WHERE user_id = ? ORDER BY project_id DESC",
            (LOCAL_USER_ID,), fetch=True)

    def get_project(self, project_id: int) -> dict | None:
        rows = self._run(
            "SELECT * FROM research_projects WHERE project_id = ? AND user_id = ?",
            (project_id, LOCAL_USER_ID), fetch=True)
        return rows[0] if rows else None

    def update_project(self, project_id: int, title: str, description: str) -> bool:
        cursor = self._run(
            "UPDATE research_projects SET project_title = ?, description = ? "
            "WHERE project_id = ? AND user_id = ?",
            (self._check_title(title), description.strip(), project_id, LOCAL_USER_ID))
        return cursor.rowcount == 1

    def delete_project(self, project_id: int) -> bool:
        cursor = self._run(
            "DELETE FROM research_projects WHERE project_id = ? AND user_id = ?",
            (project_id, LOCAL_USER_ID))
        return cursor.rowcount == 1

    def add_paper(self, project_id: int, paper_id: str, file_name: str,
                  page_count: int, status: str = "embedded") -> None:
        if self.get_project(project_id) is None:
            raise DatabaseError("That project does not exist.")
        self._run(
            "INSERT INTO research_papers (paper_id, project_id, file_name, page_count, "
            "processing_status) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(paper_id) DO UPDATE SET page_count = excluded.page_count, "
            "processing_status = excluded.processing_status",
            (paper_id, project_id, file_name, page_count, status))

    def list_papers(self, project_id: int) -> list[dict]:
        return self._run(
            "SELECT p.paper_id, p.file_name, p.page_count, p.processing_status, "
            "p.upload_date, p.paper_title, p.authors, p.publication_year FROM research_papers p "
            "JOIN research_projects r ON r.project_id = p.project_id "
            "WHERE p.project_id = ? AND r.user_id = ? ORDER BY p.upload_date DESC",
            (project_id, LOCAL_USER_ID), fetch=True)

    def save_paper_details(self, paper_id: str, title: str, authors: str, year: int | None) -> None:
        if year is not None and not 1900 <= year <= 2100:
            raise DatabaseError("The year must be between 1900 and 2100.")
        cursor = self._run(
            "UPDATE research_papers SET paper_title = ?, authors = ?, publication_year = ? "
            "WHERE paper_id = ? AND project_id IN "
            "(SELECT project_id FROM research_projects WHERE user_id = ?)",
            (title.strip()[:300], authors.strip()[:500], year, paper_id, LOCAL_USER_ID))
        if cursor.rowcount == 0:
            raise DatabaseError("That paper does not exist.")

    def add_chat(self, project_id: int, question: str, answer: str,
                 sources: list[dict] | None = None) -> None:
        """sources: [{"number": 2, "file_name": "a.pdf", "page_number": 7}, ...]"""
        if self.get_project(project_id) is None:
            raise DatabaseError("That project does not exist.")
        self._run(
            "INSERT INTO chat_history (project_id, question, answer, sources) VALUES (?, ?, ?, ?)",
            (project_id, question.strip(), answer, json.dumps(sources or [])))

    def list_chat(self, project_id: int, limit: int = 20) -> list[dict]:
        rows = self._run(
            "SELECT c.question, c.answer, c.sources, c.created_at FROM chat_history c "
            "JOIN research_projects r ON r.project_id = c.project_id "
            "WHERE c.project_id = ? AND r.user_id = ? "
            "ORDER BY c.chat_id DESC LIMIT ?",
            (project_id, LOCAL_USER_ID, limit), fetch=True)
        for row in rows:
            try:
                row["sources"] = json.loads(row["sources"])
            except (TypeError, ValueError):
                row["sources"] = []
        return rows

    def save_summary(self, paper_id: str, text: str, was_shortened: bool,
                     model_name: str) -> None:
        self._run(
            "INSERT INTO paper_summaries (paper_id, summary_text, was_shortened, model_name) "
            "VALUES (?, ?, ?, ?) ON CONFLICT(paper_id) DO UPDATE SET "
            "summary_text = excluded.summary_text, was_shortened = excluded.was_shortened, "
            "model_name = excluded.model_name, created_at = CURRENT_TIMESTAMP",
            (paper_id, text, int(was_shortened), model_name))

    def get_summary(self, paper_id: str) -> dict | None:
        rows = self._run(
            "SELECT s.summary_text, s.was_shortened, s.model_name, s.created_at "
            "FROM paper_summaries s JOIN research_papers p ON p.paper_id = s.paper_id "
            "JOIN research_projects r ON r.project_id = p.project_id "
            "WHERE s.paper_id = ? AND r.user_id = ?",
            (paper_id, LOCAL_USER_ID), fetch=True)
        return rows[0] if rows else None

    def save_review(self, project_id: int, title: str, content: str) -> int:
        if self.get_project(project_id) is None:
            raise DatabaseError("That project does not exist.")
        if not title.strip() or not content.strip():
            raise DatabaseError("A review needs a title and some text.")
        cursor = self._run(
            "INSERT INTO literature_reviews (project_id, review_title, review_content) "
            "VALUES (?, ?, ?)", (project_id, title.strip(), content))
        return cursor.lastrowid

    def list_reviews(self, project_id: int) -> list[dict]:
        return self._run(
            "SELECT l.review_id, l.review_title, l.review_content, l.created_at "
            "FROM literature_reviews l JOIN research_projects r ON r.project_id = l.project_id "
            "WHERE l.project_id = ? AND r.user_id = ? ORDER BY l.review_id DESC",
            (project_id, LOCAL_USER_ID), fetch=True)

    def delete_review(self, review_id: int, project_id: int) -> bool:
        cursor = self._run(
            "DELETE FROM literature_reviews WHERE review_id = ? AND project_id = ?",
            (review_id, project_id))
        return cursor.rowcount > 0

    def project_stats(self) -> list[dict]:
        """One row per project with simple counts, for the analytics pages."""
        return self._run(
            "SELECT r.project_id, r.project_title, "
            "(SELECT COUNT(*) FROM research_papers p WHERE p.project_id = r.project_id) AS papers, "
            "(SELECT COALESCE(SUM(p.page_count), 0) FROM research_papers p "
            " WHERE p.project_id = r.project_id) AS pages, "
            "(SELECT COUNT(*) FROM paper_summaries s JOIN research_papers p "
            " ON p.paper_id = s.paper_id WHERE p.project_id = r.project_id) AS summaries, "
            "(SELECT COUNT(*) FROM literature_reviews l WHERE l.project_id = r.project_id) AS reviews, "
            "(SELECT COUNT(*) FROM chat_history c WHERE c.project_id = r.project_id) AS questions "
            "FROM research_projects r WHERE r.user_id = ? ORDER BY r.project_title",
            (LOCAL_USER_ID,), fetch=True)

    def questions_per_day(self, project_id: int | None = None) -> list[dict]:
        """Number of chat questions per UTC day (one project, or all projects)."""
        sql = ("SELECT DATE(c.created_at) AS day, COUNT(*) AS questions "
               "FROM chat_history c JOIN research_projects r ON r.project_id = c.project_id "
               "WHERE r.user_id = ? ")
        params: tuple = (LOCAL_USER_ID,)
        if project_id is not None:
            sql += "AND c.project_id = ? "
            params += (project_id,)
        sql += "GROUP BY DATE(c.created_at) ORDER BY day"
        return self._run(sql, params, fetch=True)

    def save_analysis(self, project_id: int, kind: str, paper_names: list[str],
                      content: str, model_name: str) -> int:
        if self.get_project(project_id) is None:
            raise DatabaseError("That project does not exist.")
        if not content.strip():
            raise DatabaseError("There is no text to save.")
        cursor = self._run(
            "INSERT INTO project_analyses (project_id, kind, paper_names, content, model_name) "
            "VALUES (?, ?, ?, ?, ?)",
            (project_id, kind, ", ".join(paper_names), content, model_name))
        return cursor.lastrowid

    def list_analyses(self, project_id: int, kind: str | None = None) -> list[dict]:
        sql = ("SELECT a.analysis_id, a.kind, a.paper_names, a.content, a.model_name, "
               "a.created_at FROM project_analyses a "
               "JOIN research_projects r ON r.project_id = a.project_id "
               "WHERE a.project_id = ? AND r.user_id = ? ")
        params: tuple = (project_id, LOCAL_USER_ID)
        if kind is not None:
            sql += "AND a.kind = ? "
            params += (kind,)
        sql += "ORDER BY a.analysis_id DESC"
        return self._run(sql, params, fetch=True)

    def delete_analysis(self, analysis_id: int, project_id: int) -> bool:
        cursor = self._run(
            "DELETE FROM project_analyses WHERE analysis_id = ? AND project_id = ?",
            (analysis_id, project_id))
        return cursor.rowcount > 0