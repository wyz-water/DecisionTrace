# Prototype and PoC implementation scope

## Running the prototype

Use the root README. The revised source and `eval/` are included in this archive. The original repository URL and the final Part III commit URL must be provided by the team after review and push; the archive does not constitute a remote repository or deployed service.

| Component | Implemented in this revision | Evidence |
|---|---|---|
| Discussion import, extraction, candidate review | Existing workflow retained; source validation and provenance improved | Backend tests and offline runs |
| Chains, submission, verdicts | Existing workflow plus server-side invariants | HTTP regression suite |
| Tasks and dependencies | Create/delete edges, duplicate/cycle/project validation, computed board | HTTP regression suite; React UI source added |
| Local demo | Two-group seed data; schema initializes before seed | Seed command succeeded |
| Evaluation | Pre/post rule comparison, strict optional LLM runner, field metrics, fixed-unit kappa and offline controlled scenario annotation workflow | `eval/runs/` |
| Authentication / production deployment | Not implemented | Open risk |
| Frontend startup, lint and build | Team reports local checks passed | Full browser workflow acceptance remains pending |

No live DeepSeek requests or participant studies were performed. The optional LLM path must be tested with appropriate credentials and permission to transmit the discussion text. Controlled scenario annotations, actual experimental results, recorded demo video, slide deck and team-approved repository link remain to be completed. Historical real-meeting evidence is unavailable and is recorded as a limitation. The included presentation outline is not a recorded demo or a finished slide deck.
