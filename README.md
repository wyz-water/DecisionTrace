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
    revisions as new nodes)   approve / hold / reject a point)
                                        Approved point
                                              ↓
Execution (tasks, topological order, AI checks)
        ←──── supervisor watches read-only, per group ────
```

Key rules:

- **Approval is a selection.** Submission applies to the chain. The
  supervisor can approve any confirmed point, including an earlier one.
  Other pending or held points become *Rejected*. Untouched drafts keep
  their status. Approval locks the chain against further revisions.
- Deleting a discussion removes its candidates and clears both source
  links on the confirmed decisions. The decisions and their history remain.
  Deleting a project removes its records. If the project still has legacy
  snapshots, arguments or decision dependencies, deletion returns HTTP 409.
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

Recommended Python 3.11+ and Node.js 22.13+ (tested on Windows with Python 3.12.6 and Node.js 24.16.0). Keep the backend local. **The prototype has no authentication.**

Start in the project root. Choose one setup below. Use a fresh virtual environment when switching Python versions. Reusing an old directory can leave incompatible compiled packages behind.

Windows PowerShell (use `py -0p` to check the installed interpreters)

```powershell
Set-Location backend
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install -r requirements-tested.txt
.\.venv312\Scripts\python.exe -m pip check
.\.venv312\Scripts\Activate.ps1
```

If PowerShell blocks activation, use `.\.venv312\Scripts\python.exe` in place of `python` in the commands below while in `backend`.

macOS/Linux

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-tested.txt
python -m pip check
```

Use `requirements-tested.txt` for this version. The historical Part II `requirements.txt` has different pins and requires Python 3.11 or later.

Optional demo data (destructive: **only use on a disposable database or back up your data first**):

```bash
python seed_demo.py
```

The seed script replaces all current projects in `backend/decisiontrace.db` with two example groups and refreshes `decisiontrace.pristine.db`. Skip it to keep your own projects. **Back up an existing database before the first server start.** Startup adds missing columns to older databases, leaves unknown historical values empty and clears invalid candidate references. Running the tests alone does not upgrade your database.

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

From `frontend/`, run `npm run build`, `npm run lint` and `node ../scripts/check_i18n_acceptance.mjs` to verify the production build, lint rules and locale dictionaries.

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

The archived Part III run in `eval/runs/backend-tests.txt` records 56 passing tests. The current suite also covers older database upgrades, project and discussion deletion, approval eligibility, execution warnings and demo data integrity.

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

## Part III - Final Post-Defence Revision (V6)

The final revision focuses on design rationale, alternatives,
design trade-offs, and comparative PoC evaluation.

- [Design Rationale](docs/part3/12-design-rationale-post-defence.md)
- [Comparative PoC Evaluation](docs/part3/13-design-alternative-poc-EN.md)
- [Consistency Audit](docs/part3/14-final-consistency-audit.md)

The recorded audit and PoC results apply to the tested
source revision 5d1edab. Subsequent changes require verification.
