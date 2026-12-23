# Open issues and risks — final revision

| Risk | Status and consequence |
|---|---|
| No authentication or project authorisation | Production blocker; role views are not security boundaries |
| Concurrent verdicts/dependencies | Sequential checks pass; atomicity and uniqueness remain unverified |
| Chain submission/locking | Gate is chain-level; immutable per-version snapshot and controlled reopening not implemented |
| Strict approval burden | Need for mandatory review not validated; retain log/advisory alternatives |
| Synthetic extraction evidence | R01 completed, but no real-meeting validity; exact matching and post-hoc agreement revision limit claims |
| Efficiency and review benefits | Formal quality-matched studies not completed |
| External model/grounding | Possible unsupported outputs, privacy, cost; keep human review and offline default |
| Provenance | Legacy nullable fields and unverified actors; no fabricated history |
| Frontend and performance | Historical browser regression/build evidence exists; final static localisation passes; no fresh full browser or load test |
| Database cleanup | Final passing backend suite reports SQLite connection ResourceWarning; investigate cleanup |
| Raw evidence retention | Full frozen workspace not tracked in source archive; preserve original local records |

Final sequential backend and targeted verification passed; those tests do not remove production or user-value risks.

E16 demonstrates that post-submission editing or appending can still receive a verdict under the implemented live-review semantics. This is not a failure of the existing contract; it is a reason to choose and document an explicit review policy. Source-span membership is not semantic validation of candidate fields. Graph warnings do not enforce every task status transition. See the V6 comparison and consistency audit.

V7 latest verification and PR #50 rationale: `15-v7-final-verification.md`; historical and latest evidence are versioned separately.
