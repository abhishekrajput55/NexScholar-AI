r"""Checks that this computer is ready to run NexScholar AI.

Run:  .\.venv\Scripts\python.exe check_setup.py
It never prints your API key.
"""
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PACKAGES = [
    "streamlit", "python-dotenv", "google-genai", "pymupdf",
    "sentence-transformers", "chromadb", "python-docx", "plotly",
]
problems = []


def report(ok: bool, label: str, hint: str = "") -> None:
    print(f"[{'OK' if ok else 'FAIL'}] {label}")
    if not ok:
        problems.append(f"{label}. {hint}".strip())


# 1. Python version
version = sys.version_info
report(version[:2] == (3, 12), f"Python {version.major}.{version.minor}.{version.micro}",
       "Project was built and tested on Python 3.12")

# 2. Packages: installed version must match requirements.txt
pinned = {}
requirements = ROOT / "requirements.txt"
if requirements.exists():
    for line in requirements.read_text(encoding="utf-8").splitlines():
        if "==" in line and not line.startswith("#"):
            name, wanted = line.split("==", 1)
            pinned[name.strip().lower()] = wanted.strip()
report(requirements.exists(), "requirements.txt found", "Restore requirements.txt")

for package in PACKAGES:
    try:
        installed = metadata.version(package)
    except metadata.PackageNotFoundError:
        report(False, f"{package} installed", "Run: .\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt")
        continue
    wanted = pinned.get(package)
    if wanted is None:
        report(False, f"{package} {installed} is listed in requirements.txt", "Add it to requirements.txt")
    else:
        report(installed == wanted, f"{package} {installed} (requirements.txt says {wanted})",
               "Versions differ; reinstall from requirements.txt")

# 3. Settings and secrets (the key itself is never printed)
sys.path.insert(0, str(ROOT))
try:
    import config
    report(bool(config.GEMINI_API_KEY), "GEMINI_API_KEY is set in .env",
           "Copy .env.example to .env and add your key")
    print(f"      model: {config.GEMINI_MODEL}")
except Exception as error:
    report(False, "config.py loads", str(error))

report((ROOT / ".env").exists(), ".env file exists", "Copy .env.example to .env")
gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8").split() if (ROOT / ".gitignore").exists() else []
for entry in (".env", ".venv/", "data/"):
    report(entry in gitignore, f".gitignore protects {entry}", f"Add {entry} to .gitignore")

# 4. Database opens
try:
    import tempfile

    from database.db_manager import Database
    with tempfile.TemporaryDirectory() as folder:
        Database(Path(folder) / "check.db").list_projects()
    report(True, "SQLite database layer works")
except Exception as error:
    report(False, "SQLite database layer works", str(error))

print()
if problems:
    print(f"{len(problems)} problem(s) found:")
    for item in problems:
        print(f" - {item}")
    sys.exit(1)
print("Everything looks ready. Start the app with: .\\.venv\\Scripts\\python.exe -m streamlit run app.py")