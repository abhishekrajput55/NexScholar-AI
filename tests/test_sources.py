import sqlite3
import tempfile
import unittest
from pathlib import Path

from database.db_manager import Database
from modules.rag_pipeline import cited_sources


class SourcesTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "t.db"

    def tearDown(self):
        self.folder.cleanup()

    def test_sources_are_saved_with_the_answer(self):
        db = Database(self.path)
        project = db.create_project("P")
        sources = [{"number": 2, "file_name": "a.pdf", "page_number": 7}]
        db.add_chat(project, "Which optimizer?", "Adam [2].", sources)
        row = db.list_chat(project)[0]
        self.assertEqual(row["sources"], sources)
        self.assertEqual(row["answer"], "Adam [2].")

    def test_chat_without_sources_still_works(self):
        db = Database(self.path)
        project = db.create_project("P")
        db.add_chat(project, "Q?", "No evidence.")
        self.assertEqual(db.list_chat(project)[0]["sources"], [])

    def test_old_database_without_the_column_is_upgraded_and_keeps_its_data(self):
        connection = sqlite3.connect(self.path)
        connection.executescript("""
            CREATE TABLE users (user_id INTEGER PRIMARY KEY, name TEXT);
            CREATE TABLE research_projects (project_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER, project_title TEXT, description TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE chat_history (chat_id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER, question TEXT NOT NULL, answer TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            INSERT INTO users VALUES (1, 'Local user');
            INSERT INTO research_projects (project_id, user_id, project_title, description)
                VALUES (1, 1, 'Old', '');
            INSERT INTO chat_history (project_id, question, answer) VALUES (1, 'Old Q', 'Old A [1]');
        """)
        connection.commit()
        connection.close()
        db = Database(self.path)                      # must not crash
        rows = db.list_chat(1)
        self.assertEqual(rows[0]["question"], "Old Q")
        self.assertEqual(rows[0]["sources"], [])
        db.add_chat(1, "New Q", "New A", [{"number": 1, "file_name": "b.pdf", "page_number": 3}])
        self.assertEqual(db.list_chat(1)[0]["sources"][0]["page_number"], 3)

    def test_cited_sources_lists_only_cited_passages(self):
        result = {"hits": [{"file_name": "a.pdf", "page_number": 1},
                           {"file_name": "b.pdf", "page_number": 9},
                           {"file_name": "c.pdf", "page_number": 4}],
                  "cited": [2, 3]}
        self.assertEqual(cited_sources(result), [
            {"number": 2, "file_name": "b.pdf", "page_number": 9},
            {"number": 3, "file_name": "c.pdf", "page_number": 4}])

    def test_no_citations_gives_empty_list(self):
        self.assertEqual(cited_sources({"hits": [], "cited": []}), [])


if __name__ == "__main__":
    unittest.main()