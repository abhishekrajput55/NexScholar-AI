import sqlite3
import tempfile
import unittest
from unittest import mock
from contextlib import closing
from datetime import datetime
from pathlib import Path

import backup_data
from backup_data import BackupError


def make_db(path, value):
    with closing(sqlite3.connect(str(path))) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS t (v TEXT)")
        conn.execute("DELETE FROM t")
        conn.execute("INSERT INTO t VALUES (?)", (value,))
        conn.commit()


def read_db(path):
    with closing(sqlite3.connect(str(path))) as conn:
        return conn.execute("SELECT v FROM t").fetchone()[0]


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        root = Path(self.tmp.name)
        self.db = root / "data" / "nexscholar.db"
        self.chroma = root / "data" / "chroma_db"
        self.backups = root / "backups"
        self.db.parent.mkdir()
        self.chroma.mkdir()
        (self.chroma / "vectors.bin").write_text("v1")
        make_db(self.db, "first")

    def tearDown(self):
        self.tmp.cleanup()

    def backup(self, second=0):
        return backup_data.make_backup(self.db, self.chroma, self.backups,
                                       now=datetime(2026, 1, 1, 10, 0, second))

    def test_backup_copies_database_and_vectors(self):
        target = self.backup()
        self.assertEqual(read_db(target / "nexscholar.db"), "first")
        self.assertEqual((target / "chroma_db" / "vectors.bin").read_text(), "v1")

    def test_missing_database_is_an_error(self):
        self.db.unlink()
        with self.assertRaises(BackupError):
            self.backup()

    def test_same_second_does_not_overwrite(self):
        self.backup()
        with self.assertRaises(BackupError):
            self.backup()

    def test_list_backups(self):
        self.backup(1)
        self.backup(2)
        names = [p.name for p in backup_data.list_backups(self.backups)]
        self.assertEqual(names, ["backup_20260101_100001", "backup_20260101_100002"])
        self.assertEqual(backup_data.list_backups(self.backups / "nope"), [])

    def test_restore_brings_old_data_back_and_keeps_safety_copy(self):
        target = self.backup(1)
        make_db(self.db, "second")
        (self.chroma / "vectors.bin").write_text("v2")
        backup_data.restore_backup(target.name, self.db, self.chroma, self.backups,
                                   now=datetime(2026, 1, 1, 11, 0, 0))
        self.assertEqual(read_db(self.db), "first")
        self.assertEqual((self.chroma / "vectors.bin").read_text(), "v1")
        safety = self.backups / "backup_before_restore_20260101_110000"
        self.assertEqual(read_db(safety / "nexscholar.db"), "second")
        self.assertEqual((safety / "chroma_db" / "vectors.bin").read_text(), "v2")

    def test_restore_unknown_or_unsafe_name_is_refused(self):
        for name in ["backup_missing", "..", "../data"]:
            with self.assertRaises(BackupError):
                backup_data.restore_backup(name, self.db, self.chroma, self.backups)
        self.assertEqual(read_db(self.db), "first")

    def test_corrupt_backup_is_refused_and_data_untouched(self):
        target = self.backup(1)
        (target / "nexscholar.db").write_bytes(b"this is not a database" * 100)
        with self.assertRaises(BackupError):
            backup_data.restore_backup(target.name, self.db, self.chroma, self.backups)
        self.assertEqual(read_db(self.db), "first")

    def test_restore_blocked_by_open_files_changes_nothing(self):
        target = self.backup(1)
        make_db(self.db, "second")
        (self.chroma / "vectors.bin").write_text("v2")
        with mock.patch("backup_data._move", side_effect=PermissionError("in use")):
            with self.assertRaises(BackupError) as ctx:
                backup_data.restore_backup(target.name, self.db, self.chroma, self.backups,
                                           now=datetime(2026, 1, 1, 11, 0, 0))
        self.assertIn("Close the app", str(ctx.exception))
        self.assertEqual(read_db(self.db), "second")
        self.assertEqual((self.chroma / "vectors.bin").read_text(), "v2")
        self.assertFalse((self.chroma.parent / "chroma_db_restoring").exists())

    def test_database_failure_puts_old_vectors_back(self):
        target = self.backup(1)
        make_db(self.db, "second")
        (self.chroma / "vectors.bin").write_text("v2")
        real = backup_data._copy_database
        calls = []

        def flaky(src, dst):
            calls.append(src)
            if len(calls) == 2:  # the first call is the safety copy
                raise sqlite3.OperationalError("locked")
            return real(src, dst)

        with mock.patch("backup_data._copy_database", side_effect=flaky):
            with self.assertRaises(BackupError):
                backup_data.restore_backup(target.name, self.db, self.chroma, self.backups,
                                           now=datetime(2026, 1, 1, 11, 0, 0))
        self.assertEqual(read_db(self.db), "second")
        self.assertEqual((self.chroma / "vectors.bin").read_text(), "v2")

    def test_check_database(self):
        self.assertTrue(backup_data.check_database(self.db))
        bad = self.db.parent / "bad.db"
        bad.write_bytes(b"garbage" * 200)
        self.assertFalse(backup_data.check_database(bad))


if __name__ == "__main__":
    unittest.main()