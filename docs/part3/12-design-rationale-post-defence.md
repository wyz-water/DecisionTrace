# Post-defence design rationale: continuity, alternatives and evidence

## Why the project evolved rather than changed its core problem

The 11 October concept (`../idea_submission_extracted.txt`) addresses traceability of decision reasoning, commitments, dependencies and change, not general task management. The initial SRS describes a broad team audience; its SWOT also acknowledges no real users yet. The November feedback (C13, C17, C25–C26 and `../design/repositioning-draft.md`) questioned the target users, recording burden and value of separate argument/storyboard views. The team lead recalls that reflection began after this feedback: a student-only workflow did not explicitly account for supervision and the settlement of key choices. Course projects offer a familiar, bounded context in which students propose and revise and supervisors guide. This is a design rationale, not an independent user survey.

| Original concept | Final design response | Trade-off |
|---|---|---|
| Decision and rationale | Topic-level chain and per-version reasoning/discussion | More state and maintenance than a good ADR |
| Commitment | Tasks reference the selected decision | Restricts execution to the chosen baseline |
| Dependency | Task DAG and derived readiness | Decision-level dependency candidates were removed |
| Change | Append revisions, preserve comments and selection | Automated impact preview, severity cascade and snapshots were reduced or removed |
| Human verification | Candidate confirmation plus supervisor review of key versions | Additional review work; not all student choices require approval |

The core problem remains; the scope and solution design evolved. C26 and PR #37 already implemented the main repositioning in Part II. Part III makes the new workflow internally consistent rather than inventing a second pivot. A simple versioned decision log with evidence and comments is a serious alternative; a chain-level status with an explicit selected_version_id or immutable review snapshot could also express the execution baseline. The current node-level design reuses the existing relationships and enforces explicit review and task association. No measured superiority over these alternatives is claimed.

## Why evaluate review-to-execution consistency

If approval selects a non-latest version, using the newest node for tasks or allowing silent edits makes the approval ambiguous. Server-side checks must protect submission, selection and locking. The post-defence A/B experiment reproduced existing Part III gaps on archived Part II, then tested an isolated minimal correction (6/9 to 9/9; both 40/40). The final archive was independently retested with no patch: 9/9 targeted cases and 56/56 existing tests. See `evidence/archived-design-validation/` (E13) and `evidence/final-source-verification/` (E14). This is technical design validation and regression reproduction, not discovery of new defects or proof that the supervisor role is necessary. The final implementation gates the chain, not an immutable version-specific submission; concurrency and identity authorisation are open.

## Extraction evidence is auxiliary

The 20 AI-authored fictional discussions are controlled challenge data, not real meetings. R01 used independent annotations and adjudication, but the first agreement gate failed and the protocol was amended after observing the results. Detection F1 was 66.67% for rules and 88.14% for DeepSeek, with title precision 84.62% and 39.39% respectively. Neither met all adoption targets; retain rules as provisional offline default with human review. Do not claim measured real-world effectiveness, semantic correctness or savings. The full frozen workspace is not included in the final Git archive; the report and revealed results are retained. No model run was repeated during final-source verification.

The instructor did not prescribe a replacement PoC. Comparative user benefits and equal-quality effort remain untested; the course-project scope does not require inventing interviews or trials. If the project continues, compare with a strong versioned log and use the result to decide whether the extra review workflow is justified.

V7 latest verification and PR #50 rationale: `15-v7-final-verification.md`; historical and latest evidence are versioned separately.
