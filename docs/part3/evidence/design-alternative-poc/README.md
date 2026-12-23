# DecisionTrace: three additional design-alternative PoCs (E15–E17)

Purpose: test genuine alternatives against design questions, not generate user data or add redundant regression counts.

Source: `DecisionTrace_Final_Source.zip` (Git archive comment 5d1edab9879a0deb99d006cb750a2bf6061801c4). Verify SHA-256 and runtime in `results.json` manifest. The script extracts a temporary copy and uses in-memory SQLite; no network/model API, source modification, or meeting transcript. Use the team's separately supplied source archive; do not overwrite production data. C17/C26 version descriptions paraphrase real requirements change records; all review actions and task fixtures are hypothetical. The lightweight alternatives are experimental code, not deployed features.

Run from a disposable environment with the tested Python/SQLAlchemy/FastAPI/Pydantic dependencies (and the backend dependencies as required):

```powershell
python run_poc.py D:/DecisionTrace_Final_Source.zip --out results.json
```

- E15: append-only versioned log vs actual chain. Same seven overlapping observable conditions; both 7/7. No user/performance superiority claim.
- E16: chain-level live review vs experimental submitted-content guard. Under a NEW, stricter fixed-content hypothesis, 4/6 vs 6/6. The two discrepant cases are NOT violations of the previous chain-level contract. No persistence/concurrency/user-reading guarantee.
- E17: total-rank-only representation vs prerequisite checklist and actual graph service. 2/6 vs 6/6 vs 6/6. Four false waiting/blocking classifications across three fixtures; a cycle cannot be represented by rank alone. Checklist is another encoding of a graph. No claim about scheduling resources, interface or throughput.

`run.txt` is actual stdout; `results.json` contains all observations, oracle permutations and environment. The accompanying CN/EN markdown reports explain implications and limitations. Integrate the docs by relative path after reviewing changes. No patch to business code is included. The 56 existing tests and nine prior scenarios were verified separately in V5, not rerun by this script. Counts overlap and must not be added.
