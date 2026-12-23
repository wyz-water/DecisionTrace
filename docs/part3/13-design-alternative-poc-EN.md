# DecisionTrace — Additional design-alternative PoCs (E15–E17)

Source: 5d1edab9879a0deb99d006cb750a2bf6061801c4. All experiments ran in isolation; application source was not changed.

## 4.6  Minimum viable decision trace (E15)

**Why / design question:** C17 retained reasoning through a separate argument layer; C26 replaced it with node discussions and supervisor verdicts. The core needs are prior choices and rationale, feedback targets, selected versions and task references. Is a chain necessary if a good versioned log can represent these relationships? Do not use a latest-only record as the sole baseline.

**How / comparison:** A is a lightweight append-only event-log prototype with version IDs, reasons, version-specific notes, a selected ID, task references and executable submission/task guards. B calls actual 5d1edab chain routes with isolated in-memory SQLite. Both receive the same two alternatives paraphrased from real C17/C26 change records. Earlier-version approval, note and task are hypothetical fixture operations, not historical events. Seven common observable conditions are checked; no speed comparison.

| Common evaluation condition | A: versioned log | B: actual chain |
| --- | --- | --- |
| Recover both titles and reasons | Met | Met |
| Feedback refers to V1 | Met | Met |
| Selected V1 rather than latest V2 | Met | Met |
| Task refers to V1 with correct text | Met | Met |
| Prevent tasks before selection | Met | Met |
| Reject task linked to unselected V2 | Met | Met |
| Create valid task successfully | Met | Met |
| Results (not statistical samples) | 7/7 | 7/7 |

**Design consequence:** Both models satisfy the tested requirements. A chain is not inherently more expressive than a good log; explicit selection and feedback references are essential. A lightweight log is plausible for sparse records. Retain the existing chain for this course prototype because it already integrates review and execution in the relational API; avoid unnecessary migration. Keep simplification as a production option.

**Limits and replication:** A is an in-memory event prototype, not a complete service with permissions/persistence. B uses direct route calls. Checks overlap; no usability, effort or supervisor comprehension study. run_poc.py and results.json (trace) contain the inputs, observations and assertions.

## 4.7  Live chain or submitted-content manifest? (E16)

**Why / design question:** E14 identifies a chain-level submitted_at gate. If a student adds or edits content after submission, should a verdict apply to the submitted content or the live version? Both semantics are possible; if a submission is a fixed review target, unguarded changes create ambiguity. Explore a stricter hypothesis: verdicts apply only to unchanged content present at the latest submission; advisory notes may still target drafts.

**How / comparison:** A uses the final source directly: submit the chain, then permit edits/additions until approval. B wraps the same routes with an experimental in-memory manifest of node IDs, title, rationale, decision maker and business status at submission. Check the target before verdict; changed content needs resubmission. Six isolated SQLite fixtures check approval, task creation, approved count and equality to submitted content. No archived application code is modified.

| Expectation under stricter semantics | A: live chain (observed) | B: manifest (observed) |
| --- | --- | --- |
| Append V2, no resubmit: deny verdict | Approved; task created | Denied; no approval/task |
| Edit V1, no resubmit: deny verdict | Approved; task created | Denied; no approval/task |
| Append V2, select unchanged V1 | Accepted; content matched | Accepted; content matched |
| Resubmit after append: allow V2 | Accepted; content matched | Accepted; content matched |
| Resubmit after edit: allow V1 | Accepted; content matched | Accepted; content matched |
| Advisory note on draft: no approval | Note accepted; no approval | Note accepted; no approval |
| Cases meeting new hypothesis | 4/6 | 6/6 |

**Design consequence:** The current design is live review, consistent with its existing chain-level semantics. The first two cases are not failures of the old requirements; they expose a choice under a new, stricter assumption. If submission fixes the review target, persist version/content snapshots, signal resubmission and make the verdict check atomic. If live collaboration dominates, explicitly show that the verdict applies to current content and flag recent edits. Keep advisory feedback available.

**Limits and replication:** B checks content equality only; it neither proves a reviewer read it nor stores full submission history. No concurrency, authorisation or transaction study. Not integrated into the application; the prior 56-test result is unchanged. See results.json (submission).

## 4.8  Fixed order, checklist and directed graph (E17)

**Why / design question:** The original concept stresses dependencies. A list is sufficient for independent tasks; does a total order express waiting and blocking when tasks run in parallel, join or form cycles? Include a lightweight prerequisite checklist rather than equating a graph visualisation with the algorithm.

**How / comparison:** A stores only a fixed rank and assumes all earlier tasks must complete. B stores each task’s direct prerequisite IDs (another encoding of the same dependency relation). C calls the final graph.py analyze_node_states and topological_order. Six small engineering fixtures cover independence, sequence, parallelism, delay, join and cycle. Exhaustive permutation checks establish valid topological orders; direct prerequisite status defines expected readiness. No meeting or participant data.

| Scenario and expected distinction | A: fixed rank | B: checklist / C: actual graph |
| --- | --- | --- |
| Independent: three tasks ready | 2 falsely waiting | Both match |
| Linear: successors wait | Matches | Both match |
| After design, two parallel tasks ready | 1 falsely waiting | Both match |
| Delayed branch, independent branch ready | 1 falsely blocked | Both match |
| Join: wait for unfinished prerequisite | Matches | Both match |
| Cycle: no valid order | Cannot express cycle | Both match |
| Cases matching all expected states | 2/6 | 6/6 / 6/6 |

**Design consequence:** Total order discards independence: four ready tasks are unnecessarily restricted across three cases. The real graph function also identifies that adding 3→1 closes 1→2→3→1. Retain explicit prerequisites and topological checks when work is non-linear. A prerequisite checklist represents the same mathematical graph and is a valid simpler UI; graph rendering is optional for simple work.

**Limits and replication:** Direct prerequisite readiness is not transitive risk propagation or resource scheduling. Whether status-update routes enforce readiness is outside this comparison. Tiny graphs, no performance or browser study. See results.json (dependencies, cycle_probe).

V7 retest / 最新复测: c37b0b9 reproduced all comparison observations, with a different source manifest. See `15-v7-final-verification.md` and `evidence/v7-final-verification/`. Original results remain unchanged.
