# Deploying NexScholar AI (notes, not yet tested on a real server)

NexScholar AI is built as a single-user local app. Putting it on the internet changes the risks,
so read this before sharing a link.

## What was prepared (Day 29)

- `GEMINI_API_KEY`, `GEMINI_MODEL` and `APP_PASSWORD` are read from the environment / `.env`
  first, then from Streamlit secrets (`.streamlit/secrets.toml` or the hosting service's Secrets box).
- If `APP_PASSWORD` is set, the app shows a password box before anything else. If it is empty
  (local use), nothing changes.
- `.streamlit/secrets.toml` is git-ignored. `.streamlit/secrets.toml.example` shows the format.

## Risks to know about

1. **Your API quota is shared with everyone who opens the link.** Always set `APP_PASSWORD`.
2. **Free-tier Gemini data may be used by Google to improve products.** Upload only public papers.
3. **The server disk may be temporary.** On many free hosts the `data/` folder (SQLite + ChromaDB)
   is wiped when the app restarts or sleeps. Check your host's rules before trusting it with work.
   `backup_data.py` only works on a machine where you can run it.
4. **The embedding model is large** (sentence-transformers needs PyTorch). Some free hosts have
   small memory limits, and the first start downloads the model. Check your host's limits.
5. **One shared database:** the app has a single local user, so everyone who has the password
   sees the same projects.

## Steps for a hosted test (Streamlit Community Cloud as an example)

1. Push the project to GitHub (private is fine; the repo must not contain `.env` or secrets).
2. Create the app from the repository, main file `app.py`.
3. Open Advanced settings and paste the three lines from `.streamlit/secrets.toml.example`
   with your real values into Secrets.
4. Open the link, enter the password, and test one upload and one question.
5. Change the API key immediately if it ever appears anywhere public.

## Before making the repository public

- Run `git ls-files` and confirm no `.env`, `data/`, `backups/` or `secrets.toml`.
- Run `git log -S"AIza"` and confirm it prints nothing.
