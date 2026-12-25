r"""Backup and restore the NexScholar AI data (SQLite database + ChromaDB vectors).

Usage (PowerShell, from the project folder):
    .\.venv\Scripts\python.exe backup_data.py                 make a backup
    .\.venv\Scripts\python.exe backup_data.py --list          show backups
    .\.venv\Scripts\python.exe backup_data.py --restore NAME --yes
Close the app before restoring. The API key (.env) is never copied.
"""
import argparse
import shutil
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

import config

BACKUP_DIR = config.BASE_DIR / "backups"
DB_NAME = "nexscholar.db"
CHROMA_NAME = "chroma_db"


class BackupError(Exception):
    """A backup or restore could not be completed."""


def _copy_database(source, target):
    """Copy a SQLite file with SQLite's own backup API (safe even if the app is open)."""
    with closing(sqlite3.connect(str(source))) as src, closing(sqlite3.connect(str(target))) as dst:
        src.backup(dst)


def check_database(path):
    """Return True when SQLite says the file is healthy."""
    try:
        with closing(sqlite3.connect(str(path))) as conn:
            return conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    except sqlite3.DatabaseError:
        return False


def make_backup(db_path=None, chroma_dir=None, backup_dir=None, now=None):
    """Create backups/backup_<time>/ and return its path."""
    db_path = Path(db_path or config.DB_PATH)
    chroma_dir = Path(chroma_dir or config.CHROMA_DIR)
    backup_dir = Path(backup_dir or BACKUP_DIR)
    if not db_path.exists():
        raise BackupError(f"Database not found: {db_path}")
    stamp = (now or datetime.now()).strftime("%Y%m%d_%H%M%S")
    target = backup_dir / f"backup_{stamp}"
    if target.exists():
        raise BackupError(f"Backup already exists: {target.name}")
    target.mkdir(parents=True)
    _copy_database(db_path, target / DB_NAME)
    if not check_database(target / DB_NAME):
        shutil.rmtree(target, ignore_errors=True)
        raise BackupError("The copied database failed the integrity check; backup removed.")
    if chroma_dir.exists():
        shutil.copytree(chroma_dir, target / CHROMA_NAME)
    return target


def list_backups(backup_dir=None):
    backup_dir = Path(backup_dir or BACKUP_DIR)
    if not backup_dir.exists():
        return []
    return sorted(p for p in backup_dir.iterdir() if p.is_dir() and p.name.startswith("backup_"))


def _move(source, target):
    """Rename a folder. On Windows this fails while another program has files open in it."""
    Path(source).rename(target)


def restore_backup(name, db_path=None, chroma_dir=None, backup_dir=None, now=None):
    """Put a backup back. The current data is first saved as backup_before_restore_<time>.

    Order matters: the vectors folder is swapped first, because that is the step that fails
    when the app is still open. Nothing else has been touched at that point. If copying the
    database fails afterwards, the old vectors are put back.
    """
    db_path = Path(db_path or config.DB_PATH)
    chroma_dir = Path(chroma_dir or config.CHROMA_DIR)
    backup_dir = Path(backup_dir or BACKUP_DIR)
    source = backup_dir / name
    if source.name != name or not source.is_dir() or not (source / DB_NAME).exists():
        raise BackupError(f"No such backup: {name}")
    if not check_database(source / DB_NAME):
        raise BackupError("That backup's database failed the integrity check; nothing changed.")
    if db_path.exists():
        stamp = (now or datetime.now()).strftime("%Y%m%d_%H%M%S")
        safety = backup_dir / f"backup_before_restore_{stamp}"
        if safety.exists():
            raise BackupError("Try again in a second (safety copy name is taken).")
        safety.mkdir(parents=True)
        _copy_database(db_path, safety / DB_NAME)
        if chroma_dir.exists():
            shutil.copytree(chroma_dir, safety / CHROMA_NAME)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    staging = chroma_dir.with_name(chroma_dir.name + "_restoring")
    old = chroma_dir.with_name(chroma_dir.name + "_old")
    for leftover in (staging, old):
        shutil.rmtree(leftover, ignore_errors=True)
    if (source / CHROMA_NAME).exists():
        shutil.copytree(source / CHROMA_NAME, staging)
    moved_old = False
    try:
        if chroma_dir.exists():
            _move(chroma_dir, old)
            moved_old = True
        if staging.exists():
            _move(staging, chroma_dir)
    except OSError as error:
        if moved_old and not chroma_dir.exists():
            _move(old, chroma_dir)
        shutil.rmtree(staging, ignore_errors=True)
        raise BackupError(
            "Could not replace the vectors folder (" + str(error) + "). "
            "Close the app and any other Python window, then try again. Nothing was changed."
        )
    try:
        _copy_database(source / DB_NAME, db_path)
    except Exception as error:
        shutil.rmtree(chroma_dir, ignore_errors=True)
        if moved_old:
            _move(old, chroma_dir)
        raise BackupError("Could not restore the database (" + str(error) + "); vectors put back.")
    shutil.rmtree(old, ignore_errors=True)
    return source


def main(argv=None):
    parser = argparse.ArgumentParser(description="Backup and restore NexScholar AI data")
    parser.add_argument("--list", action="store_true", help="show existing backups")
    parser.add_argument("--restore", metavar="NAME", help="restore the backup with this folder name")
    parser.add_argument("--yes", action="store_true", help="confirm a restore")
    args = parser.parse_args(argv)
    try:
        if args.list:
            found = list_backups()
            print("\n".join(p.name for p in found) if found else "No backups yet.")
        elif args.restore:
            if not args.yes:
                print("A restore replaces your current data. Close the app, then add --yes.")
                return 1
            restore_backup(args.restore)
            print(f"Restored {args.restore}. Your previous data was saved as backup_before_restore_*.")
        else:
            print(f"Backup created: {make_backup()}")
    except BackupError as error:
        print(f"Error: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())