# DecisionTrace

An AI decision analyst for course projects: **one supervisor, many
student groups**. Students paste their meeting discussions, the system
extracts decisions for human review, discussions grow into decision
chains, the supervisor approves a decision point per chain, and only
then does execution start — tasks, topological order, and AI checks.

## The Model

```text
Student group                          Supervisor
─────────────────────                  ─────────────────────
Meeting text (paste/import)
      ↓ extract → candidates → review
Decisions ──→ Decision chains ──submit──→ Awaiting decision
   (per-node discussion,     (full chain inline; annotate /
    revisions as new nodes)   approve / hold / reject ANY point)
                                        Approved point
                                              ↓
Execution (tasks, topological order, AI checks)
        ←──── supervisor watches read-only, per group ────
```

Key rules:

- **Approval is a selection.** The supervisor picks the decision point
  they judge best — not necessarily the newest. Choosing one overrules
  the chain's other points (they become *Rejected*), and the chain
  locks: no further revisions while it executes.
- **The AI proposes, humans confirm.** Extraction (rule engine first,
  optional LLM path) yields candidates with the exact source sentence;
  nothing is written without the human gate.
- **Everything derived is computed, never stored** — chain status,
  node states (waiting/ready/blocked), topological order, checks.
- **Numbers are project-scoped.** Chains are `#1..#N`, chain points
  read `#chain-node` (`#1-2`), free decisions `#1..#M`.

## Layout

```text
SUPERVISOR   Awaiting decision · In progress
DECIDE       Decisions · Decision chains · Intake & review
EXECUTE      Decision list · Tasks & commitments · Execution order · Problems
```

## Part III revision

This is an AI-assisted Part III working revision, not a claim that all course submission tasks are complete. See [the nine-artifact index](docs/part3/README.md) and [PoC evidence](docs/part3/04-poc-evaluation.md). Part I and Part II documents are retained unchanged as historical baselines.

### Stack and local run

Recommended Python 3.11+ (backend validated on Python 3.13.5) and Node.js 22.13+ (use a supported version compatible with the lockfile; Node 22.16.0 was available during review). Keep the backend local; **the prototype has no authentication**.

Create and activate the backend environment:

```bash
cd backend
python -m venv .venv
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the dependencies:

```bash
python -m pip install -r requirements-tested.txt
```

`requirements-tested.txt` lists direct dependencies with versions installed in the actual backend test environment; the original Part II lock-style `requirements.txt` is also retained (with HTTPX added for API tests). A clean install of either was not verified in the offline review environment.

Optional demo data (destructive: **only use on a disposable database or back up your data first**):

```bash
python seed_demo.py
```

The seed script creates tables on a clean checkout and rebuilds all demo rows. Startup also adds nullable Part III columns to older databases without inventing past provenance. Existing databases should be backed up before upgrade.

Start the backend:

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, from the project root:

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. The default API address is `http://127.0.0.1:8000`; copy `frontend/.env.example` to `.env.local` to override `VITE_API_URL`. CORS currently permits only the local development frontend origins. The backend docs are at http://127.0.0.1:8000/docs.

Frontend source was modified, but npm installation failed offline due to uncached dependencies. On your machine run `npm ci`, `npm run build` and `npm run lint`; then verify both languages and the dynamic dependency editor in Execute → Execution order. Do not represent those checks as passed until you actually run them.

### Extraction configuration

Rules are the default; no model key or network is needed. To explicitly enable the optional LLM path, set the environment variables **before** launching the backend:

macOS/Linux:

```bash
export DECISIONTRACE_EXTRACTION_MODE=llm
export DEEPSEEK_API_KEY="your-key"
```

Windows PowerShell:

```powershell
$env:DECISIONTRACE_EXTRACTION_MODE = "llm"
$env:DEEPSEEK_API_KEY = "your-key"
```

Do not commit keys or private discussion data. The server falls back to rules on LLM failure and marks the actual extraction backend on new candidates. Model calls were not executed during this revision. `backend/.env.example` is documentation for process variables; merely copying it does not load it automatically.

### Verification and PoC

From `backend/` with the environment activated:

```bash
python -m unittest discover -s tests -v
```

**Actual recorded result:** 56 passing tests (40 existing + 16 new); demo seed succeeded. See `eval/runs/backend-tests.txt`.

From project root, with the backend environment activated:

```bash
python eval/run_extraction.py --pipeline baseline --out eval/runs/synthetic-baseline.json
python eval/run_extraction.py --pipeline rules --out eval/runs/synthetic-rules.json
```

The included 20 fixtures are synthetic, not the independent real-meeting corpus required by the original evaluation plan. The optional strict LLM runner and pilot data templates are provided in `eval/`.

## Documentation and submission

- [Part III index](docs/part3/README.md): nine assignment artifacts, including actual preliminary PoC evidence, roadmap, risks and AI reflections.
- Part II: `docs/design/` (historical design baseline).
- Part I: `docs/SRS/`.
- Presentation outline: `presentation/outline.md`; final slides and actual recorded fallback demo still need to be made.
- Original instructor demo script: `docs/demo-script.md`.

Final repository URL: **team to insert after reviewing and pushing this revision**. No deployed application or trial account is included. Finish the real pilot, browser validation, member contribution confirmation, class feedback, slides and recorded demo before final submission.
