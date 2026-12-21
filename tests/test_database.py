import tempfile
import unittest
from pathlib import Path

from database.db_manager import Database, DatabaseError


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.folder.name) / "test.db")

    def tearDown(self):
        self.folder.cleanup()

    def test_create_read_update_delete(self):
        project_id = self.db.create_project("AI in Healthcare", "notes")
        self.assertEqual(self.db.get_project(project_id)["project_title"], "AI in Healthcare")
        self.assertTrue(self.db.update_project(project_id, "AI in Medicine", "new"))
        self.assertEqual(self.db.list_projects()[0]["project_title"], "AI in Medicine")
        self.assertTrue(self.db.delete_project(project_id))
        self.assertEqual(self.db.list_projects(), [])

    def test_empty_and_duplicate_titles_are_rejected(self):
        with self.assertRaises(DatabaseError):
            self.db.create_project("   ")
        self.db.create_project("NLP")
        with self.assertRaises(DatabaseError):
            self.db.create_project("NLP")

    def test_deleting_a_project_deletes_its_children(self):
        pid = self.db.create_project("Agriculture")
        self.db._run("INSERT INTO research_papers (paper_id, project_id, file_name, page_count) "
                     "VALUES ('p1', ?, 'a.pdf', 3)", (pid,))
        self.db._run("INSERT INTO chat_history (project_id, question, answer) "
                     "VALUES (?, 'q', 'a')", (pid,))
        self.db.delete_project(pid)
        self.assertEqual(self.db._run("SELECT * FROM research_papers", fetch=True), [])
        self.assertEqual(self.db._run("SELECT * FROM chat_history", fetch=True), [])

    def test_bad_paper_status_is_rejected(self):
        pid = self.db.create_project("X")
        with self.assertRaises(DatabaseError):
            self.db._run("INSERT INTO research_papers (paper_id, project_id, file_name, "
                         "page_count, processing_status) VALUES ('p', ?, 'a', 1, 'oops')", (pid,))

    def test_papers_and_chats_stay_inside_their_project(self):
        a = self.db.create_project("A")
        b = self.db.create_project("B")
        self.db.add_paper(a, "a-1", "one.pdf", 5)
        self.db.add_paper(a, "a-1", "one.pdf", 6)      # same paper again: updated, not duplicated
        self.db.add_chat(a, "q", "answer")
        self.assertEqual([p["page_count"] for p in self.db.list_papers(a)], [6])
        self.assertEqual(self.db.list_papers(b), [])
        self.assertEqual(self.db.list_chat(b), [])
        self.assertEqual(self.db.list_chat(a)[0]["question"], "q")

    def test_cannot_add_to_missing_project(self):
        with self.assertRaises(DatabaseError):
            self.db.add_paper(999, "x", "x.pdf", 1)


if __name__ == "__main__":
    unittest.main()