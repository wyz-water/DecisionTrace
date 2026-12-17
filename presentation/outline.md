# Part III presentation and demo plan

12 minutes total: approximately 10 minutes presentation/demo + 2 minutes Q&A.

| Time | Slide / segment | Content |
|---|---|---|
| 0:00–1:00 | Problem and scope | One supervisor, multiple student groups; human-gated decisions |
| 1:00–3:00 | Refined architecture | Before/after approval guard, approved-node binding, dynamic DAG, source trace |
| 3:00–5:00 | PoC evidence | 56 tests; 20 synthetic fixture comparison; field results and limitations; replace with independent pilot results when available |
| 5:00–8:00 | Live demo | Import discussion; review candidate; submit chain; supervisor selects older node; create tasks and dependency; show readiness and rejected cycle |
| 8:00–9:00 | AI-assisted development | One change from defect to test evidence, review process |
| 9:00–10:00 | Production plan | Identity, concurrency, real evaluation, deployment |
| 10:00–12:00 | Q&A | Rationale and alternatives |

## Before presentation

- Run backend tests and seed demo on a disposable database.
- Install dependencies and verify both frontend locale paths, edge add/remove, supervisor board.
- Record a short fallback video using the working system (no video is included here).
- Produce slides based on the actual final results and upload them and video before class.
- Record instructor feedback and Q&A in `feedback.md`; link each change to an artifact or commit.
