# Post-defence evaluation scope

**Version note (V7):** historical checks in this document refer to `5d1edab` or earlier. Latest archive `c37b0b9` was retested separately: 66/66 backend, 9/9 targeted, 292 matched and 265 required locale keys; E15–E17 outcomes reproduced. See [E18](15-v7-final-verification.md). No fresh browser, build, R01 or user study.


The original protocol and completed R01 are retained as historical auxiliary technical evaluation. AI-authored fictional discussions are not representative meetings. Report and reveal JSON are available, but the full frozen workspace is not tracked. The first annotation gate failed and the revision was post-hoc; neither algorithm met all adoption conditions. Do not describe the synthetic corpus as a completed real-user study.

Why evaluate approval–execution integrity: the revised design allows approval of an earlier version. Without server-side constraints, an unsubmitted chain can receive a verdict, a missing task decision can resolve to the newest version, or accepted content can change silently. The archived reproduction compared A (original Part II, 6/9) with B (isolated refinement, 9/9), retaining 40/40 original tests. Final source C independently passes 9/9 and 56/56 existing tests with no patch. These are engineering validation and regression reproduction. They do not establish that chains or compulsory approval are superior to a good log. The design question, alternatives, method, consequences and limits are detailed in `12-design-rationale-post-defence.md`; raw evidence is under `evidence/archived-design-validation/` and `evidence/final-source-verification/`.

The team did not run a new model, user or browser experiment for this update. Equal-quality effort and review benefits remain open. Preserve raw results rather than inventing a stronger PoC claim.
