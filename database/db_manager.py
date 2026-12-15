"""All SQLite work happens here. The rest of the app never writes SQL."""
import sqlite3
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
            with self._connect() as connection:
                connection.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
                connection.execute(
                    "INSERT OR IGNORE INTO users (user_id, name) VALUES (?, ?)",
                    (LOCAL_USER_ID, "Local user"),
                )
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not set up the database: {error}") from error

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _run(self, sql: str, params: tuple = (), fetch: bool = False):
        try:
            with self._connect() as connection:   # commits, or rolls back on error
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