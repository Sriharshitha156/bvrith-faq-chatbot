# Running This Project in VS Code, Troubleshooting, and Pushing to GitHub

---

## 1. Prerequisites

- **VS Code** with the **Python extension** (Microsoft) installed.
- **Python 3.10+** installed and on your PATH (`python3 --version` in a terminal).
- **Git** installed (`git --version`).
- A **GitHub Personal Access Token** with model access, for the chatbot
  (GPT-4o mini via GitHub Models) — create one at
  https://github.com/settings/tokens (see step 5 below for the exact scope).
- An **OpenRouter API key** (for embeddings/test-generator/judge) —
  https://openrouter.ai/keys

---

## 2. Open the project in VS Code

1. Unzip `bvrith_faq_bot.zip` somewhere on your machine.
2. In VS Code: **File → Open Folder…** → select the unzipped `bvrith_faq_bot_export`
   folder (rename it to whatever you like, e.g. `bvrith_faq_bot`).
3. Open the integrated terminal: **Terminal → New Terminal** (or `Ctrl+backtick`).

---

## 3. Create and select a virtual environment

In the VS Code terminal:

```bash
python3 -m venv venv
```

**Windows (PowerShell):**
```powershell
venv\Scripts\Activate.ps1
```
**macOS/Linux:**
```bash
source venv/bin/activate
```

Then tell VS Code to use it: open the Command Palette (`Ctrl+Shift+P` /
`Cmd+Shift+P`) → **"Python: Select Interpreter"** → pick the one showing
`./venv/bin/python` (or `.\venv\Scripts\python.exe` on Windows). This makes
VS Code's built-in "Run" button and debugger use the same environment as
your terminal.

Install dependencies:
```bash
pip install -r requirements.txt
```

---

## 4. Set up your API keys

Copy the example env file and fill in your real keys:
```bash
cp .env.example .env
```
Edit `.env` in VS Code:
```
GITHUB_TOKEN=ghp_your_real_token
OPENROUTER_API_KEY=sk-or-your_real_key
JUDGE_API_KEY=
```
`src/config.py` loads `.env` automatically via `python-dotenv` — you do
**not** need to `export` these manually in every new terminal, as long as
you run Python from the project root (where `.env` lives).

**`.env` is already in `.gitignore`** — it will never be committed. Only
`.env.example` (with placeholder values) is tracked in git.

### Getting a GitHub Models token
1. https://github.com/settings/tokens → **Generate new token (classic or fine-grained)**.
2. Fine-grained tokens: under **Permissions**, enable **Models** (read access).
   Classic tokens: GitHub Models currently works with a plain classic PAT with
   no special scope — check https://docs.github.com/en/github-models for the
   current requirement, since GitHub has adjusted this before.
3. Paste the token into `.env` as `GITHUB_TOKEN`.

---

## 5. Run it

All commands run from the project root, with the venv activated.

```bash
# 1. Build the vector index (first time, or after editing the knowledge base doc)
python -m src.ingest

# 2. Sanity-check retrieval
python -m src.rag_chain

# 3. Launch the chatbot
streamlit run app.py
```

Streamlit opens a browser tab (usually `http://localhost:8501`). The eval
dashboard (`pages/dashboard.py`) appears as a second page in Streamlit's
page picker, top-left of the app, once you've run the eval suite (step 6).

To run any of the Day 5 exercise scripts, use the same `python -m` pattern,
e.g.:
```bash
python -m eval.test_edge_cases       # offline, no keys needed
python -m eval.test_routing          # needs both keys
```

### Running/debugging from VS Code's UI instead of the terminal
Open any `eval/test_*.py` file → click the Run Python File button
top-right, or set a breakpoint and press **F5** to debug. VS Code will use
whichever interpreter you selected in step 3, and will pick up `.env`
automatically **only if you launch via the terminal** — for the built-in
Run/Debug button to see your `.env`, add this to `.vscode/launch.json`:
```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: Current File",
      "type": "debugpy",
      "request": "launch",
      "program": "${file}",
      "envFile": "${workspaceFolder}/.env",
      "console": "integratedTerminal"
    }
  ]
}
```

---

## 6. Common errors and fixes

| Error | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'src'` | Running a script from the wrong directory, or not using `python -m`. | Always run from the project root using `python -m eval.test_xyz`, not `python eval/test_xyz.py`. The `-m` form makes Python treat `src`/`eval` as packages so the `sys.path.append(...)` lines in each file resolve correctly. |
| `RuntimeError: GITHUB_TOKEN is not set.` | `.env` missing, misnamed, or not in the project root. | Confirm `.env` exists at the same level as `app.py` and contains `GITHUB_TOKEN=...` with no quotes/spaces around `=`. Restart the terminal after creating it. |
| `RuntimeError: OPENROUTER_API_KEY is not set.` | Same as above, for embeddings/judge/test-gen calls. | Same fix — check `.env`. |
| `openai.NotFoundError` / `404` calling the chatbot | GitHub Models changed its endpoint hostname again. | Check https://docs.github.com/en/github-models for the current base URL, then override it: add `GITHUB_MODELS_BASE_URL=https://<new-host>/inference` to `.env`. |
| `openai.AuthenticationError` | Token expired, wrong token type, or missing model-access scope. | Regenerate the token at https://github.com/settings/tokens and confirm Models access is enabled. |
| `ModuleNotFoundError: No module named 'langchain.text_splitter'` | Older LangChain import path being used with a newer LangChain version. | Already fixed in this codebase (`from langchain_text_splitters import RecursiveCharacterTextSplitter`) — if you see this, check you installed from this project's `requirements.txt`, not a different tutorial's. |
| `sqlite3.OperationalError: unable to open database file` (Chroma) | `chroma_db/` directory doesn't exist yet or has a permissions issue. | Run `python -m src.ingest` once before `streamlit run app.py` — it creates the directory. On shared/locked-down machines, check you have write permission in the project folder. |
| `ImportError: ragas / datasets not installed` | `pip install -r requirements.txt` didn't fully succeed (often a disk-space issue on constrained machines), or you skipped it. | Run `pip install ragas datasets` directly; if disk space is the issue, free space or install in a fresh venv outside a constrained container. |
| Streamlit: `OSError: [Errno 98] Address already in use` | Port 8501 already used by another Streamlit instance. | `streamlit run app.py --server.port 8502`, or kill the old process. |
| `RateLimitError` from the model provider | Too many requests too fast (see Day 5 Session 3, Exercise 5 for the production version of this). | Wait a few seconds and retry; for batch scripts like `eval/run_suite.py`, add a small `time.sleep(1)` between test cases if you hit this repeatedly. |
| Docx-related error / "Could not find any of the expected section headings" in `src/ingest.py` | You replaced `data/BVRITH_Knowledge_Base.docx` with a different document that doesn't use the same 8 heading names. | Either keep the provided document's exact H1 titles, or update `config.SECTIONS` to match your new document's headings. |
| `AttributeError` on `response.tool_calls` in `agentic_chain.py` | Using a model/provider that doesn't support OpenAI-style function calling. | Confirm `config.GENERATION_MODEL = "gpt-4o-mini"` and that you're hitting the GitHub Models endpoint, not a non-function-calling model. |
| VS Code shows import errors (red squiggles) but the code runs fine in the terminal | VS Code is using the system Python, not your venv. | Re-run **Python: Select Interpreter** (Command Palette) and pick the venv's interpreter; reload the window if needed (**Developer: Reload Window**). |

---

## 7. Git: pushing this project to GitHub

Run these from the project root (venv can be active or not — doesn't matter for git).

### One-time setup
```bash
git init
git add .
git commit -m "Initial commit: BVRITH FAQ chatbot (Day 4 + Day 5 all sessions)"
```

Double-check secrets aren't staged before your first commit:
```bash
git status
```
`.env` should NOT appear in the list (it's in `.gitignore`). If it does
appear, stop and fix `.gitignore` before committing.

### Create the GitHub repo and connect it
Either create the repo first on github.com (no README/license, to avoid a
merge conflict with your local commit), then:
```bash
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git branch -M main
git push -u origin main
```

Or, if you have the GitHub CLI (`gh`) installed:
```bash
gh repo create <your-repo-name> --private --source=. --remote=origin --push
```

### Everyday workflow after the first push
```bash
git add .
git commit -m "Describe what changed"
git push
```

### If you ever accidentally commit `.env` or a real key
```bash
git rm --cached .env
git commit -m "Remove accidentally committed .env"
git push
```
Then **rotate the leaked key immediately** (regenerate it on GitHub/OpenRouter) —
removing it from a future commit does not erase it from git history; treat
any committed key as compromised.

### Note on gitignored runtime folders
Since `chroma_db/`, `data_store/`, and `logs/` are gitignored (they're
runtime-generated), anyone cloning your repo needs to run
`python -m src.ingest` once before `streamlit run app.py` — this is already
called out in step 5 above and in the main `README.md`.
