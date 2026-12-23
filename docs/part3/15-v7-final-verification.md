# V7 final source verification and design refinement (E18)

Tested archive: `c37b0b98acdbdc507fbd420b7691df0771e3cc16` (`DecisionTrace-main (2).zip`, SHA-256 `79cd86a88816e15c599bba8572754a9a48348a710a92cef4f21e62186ceffdf6`). The archive includes the later PR #50 changes, cleanup and uploaded PoC evidence. This is a supplied snapshot, not a claim about subsequent live remote changes. Source changes are assessed against `5d1edab9879a0deb99d006cb750a2bf6061801c4`. No business source is modified by this documentation/evidence overlay.

## Why the integrity refinements matter

| Area | Why / failure cost | How / design response | Evidence location (relative to backend unless frontend) |
|---|---|---|---|
| Approval eligibility | Approval of an inactive decision would make a non-valid choice an execution baseline. | Require CONFIRMED for approval, tasks and dependency creation; reject a legacy inactive approval before new work. | backend/app/routes/chains.py; test_lifecycle_regressions.py |
| Discussion deletion | Reused candidate IDs could falsely attribute a decision to unrelated text. | Delete the discussion’s candidates and clear both source links; keep confirmed decisions/history. | routes/discussions.py; test_deletion.py |
| Project deletion | A group removal must not erase another group or orphan legacy history. | Delete children before parents within the selected project; reject deletion with unsupported legacy records (409). | routes/projects.py; test_deletion.py |
| Database migration | Older schemas and stale source links undermine data continuity. | Add missing nullable columns; clear invalid candidate links without inventing timestamps or provenance. | app/migrations.py; test_migrations.py |
| Execution warnings | A task completed too early can hide an unmet prerequisite. | Report out-of-order started or completed tasks until prerequisites finish; retain advisory rather than mandatory scheduling. | routes/chains.py; test_lifecycle_regressions.py |
| Project switching | Old editor state or delayed requests can misdirect edits after a group change. | Bind drafts to decision/project IDs, reset state and check active project before applying results. | frontend/src/App.jsx; source review only |

This is a retrospective source-diff analysis, not a new user study. The prototype retains chain-level live review and advisory dependency warnings; the stricter submitted-content manifest remains experimental. No identity or concurrent uniqueness guarantee follows.

## Separate actual test records

| Check | Historical 5d1edab (E14–E17) | Latest c37b0b9 (E18) |
|---|---:|---:|
| Backend tests | 56/56 | 66/66 |
| Direct-route cases | 9/9 | 9/9 |
| Static locale keys (matched / required) | 286 / 259 | 292 / 265 |
| E15 version log / chain | 7/7, 7/7 | 7/7, 7/7 |
| E16 live / guard, stricter hypothesis | 4/6, 6/6 | 4/6, 6/6 |
| E17 rank / checklist / graph | 2/6, 6/6, 6/6 | 2/6, 6/6, 6/6 |

All E15–E17 result fields other than the source/environment manifest match the historical JSON exactly. The ten additional backend tests cover deletion, migration, approval eligibility, order warnings and demo data integrity. The earlier R01 extraction results, development benchmark, 11/12 browser acceptance and 14/14 targeted localisation checks retain their historical status. No fresh frontend build/lint/browser, external-model call, performance, concurrency, authentication or user study was performed. The user-effectiveness and real-meeting evidence gaps remain open.

## Reproduction and raw records

See [`evidence/v7-final-verification/README.md`](evidence/v7-final-verification/README.md), including original ZIP hash, flat ZIP normalization and separate outputs. No earlier result has been replaced.
