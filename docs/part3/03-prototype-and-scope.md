# Prototype and PoC implementation scope

Repository: https://github.com/wyz-water/DecisionTrace . Use the root README to run the local prototype. Final submitted source archive identifies commit `5d1edab9879a0deb99d006cb750a2bf6061801c4`; remote branch status was not checked. The archive was tested without altering application source.

| Implemented | Why / evidence |
|---|---|
| Discussion intake, extraction and candidate review | Preserve original context while allowing human correction; backend tests and limited synthetic comparison |
| Chains, submission, verdict and comments | Represent revision and guide selected decisions; final 9/9 checks and historical browser evidence |
| Tasks, dependencies, derived readiness | Trace selected choices to execution and reject invalid order; sequential API tests and historical demo |
| Bilingual UI | Support the team's working languages; historical browser regression and final static check |
| Local SQLite and optional external extraction | Low configuration cost; no need for live model calls to exercise core workflow |

Final checks: 56/56 backend tests and 9/9 targeted direct-route cases; static localisation check 286/259 keys. Historical lint/build and initial/U01 browser results remain in the evidence folders. No new full browser/build or DeepSeek run. No deployed trial account, verified identity, project authorisation, transactional concurrency guarantee, immutable submission snapshot or proven user benefit. See `12-design-rationale-post-defence.md` and `evidence/final-source-verification/`.
