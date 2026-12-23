# PoC evaluation

**Version note (V7):** historical checks in this document refer to `5d1edab` or earlier. Latest archive `c37b0b9` was retested separately: 66/66 backend, 9/9 targeted, 292 matched and 265 required locale keys; E15–E17 outcomes reproduced. See [E18](15-v7-final-verification.md). No fresh browser, build, R01 or user study.


## 1. Evaluation scope and evidence level

The initial extraction experiment is a preliminary engineering PoC. It is distinct from the completed controlled scenario extraction evaluation in Section 3. The 20 discussions in `eval/fixtures/synthetic.json` are constructed development examples, including explicit decisions, collective/named makers, Chinese reasons, negatives and non-decisions. They are not real meeting transcripts and were not independently double annotated. The fixtures were designed with known failure cases; they do not establish generalization. Both extractors were scored using the same revised scoring harness against the same frozen fixture bytes (SHA-256 stored in the run reports).

Question: do conservative extraction and rationale handling improve the observed behavior without losing entity recall on these fixtures?

| Metric | Part II rules | Refined rules |
|---|---:|---:|
| Detection precision | 77.78% | 87.50% |
| Detection recall | 93.33% | 93.33% |
| Detection F1 | 84.85% | 90.32% |
| title precision | 77.78% | 87.50% |
| title recall | 93.33% | 93.33% |
| rationale precision | 100.00% | 100.00% |
| rationale recall | 42.86% | 100.00% |
| decided_by precision | 46.15% | 70.00% |
| decided_by recall | 85.71% | 100.00% |
| TP / FP / FN | 14 / 4 / 1 | 14 / 2 / 1 |

The revised pipeline removed two false positives and recovered four rationale fields while preserving detection recall on the fixture set. Named-maker precision remains 70%, below the 80% target; title results meet the numeric target on this fixture only. In particular, English collective/conditional constructions and an unsupported implicit decision formulation remain weaknesses. These results support further rule refinement, not automatic adoption of an LLM. No actual LLM comparison, participant time saving or monetary cost was measured in this initial development experiment. The subsequent LLM comparison is reported separately in Section 3.

Exact source matches increased from 10 to 14; the runner records per-discussion errors and grounded predictions. Detection matching is a heuristic alignment (span/overlap/field identity); field scores count exact normalized nonempty values and therefore must be reported separately. The source guard validates textual provenance, not entailment. Timing is local microbenchmark evidence only, not production latency.

## 2. Business invariant PoCs

| Design question | Procedure and observed result | Implication |
|---|---|---|
| Can a draft receive a verdict? | HTTP test rejects 400; passing | Submission gate must be enforced server-side |
| Can selected or historical nodes of approved chain be patched? | Both rejected 400; passing | Locking protects the settled decision history |
| Can tasks attach to older approved node? | Default task appears under approved older node, not latest; passing | Use approval as selection |
| Can user create and remove graph edges? | Add edge → WAITING; delete → READY; passing | Dynamic graph closes core workflow |
| Can invalid graph edges be saved? | Duplicate, self and indirect cycle return 409; foreign chain 400; passing | Validate proposed edge before write |
| Does original proposal survive editing? | Confirmed record links candidate; original retained; re-extraction idempotent; passing | Measurable edit rate and provenance |

Evidence: `backend/tests/test_part3.py` (16 new cases), `eval/runs/backend-tests.txt`. Total 56 passing tests. The team subsequently reported a successful local rerun of all 56 tests, frontend startup, lint and build, and reproduced the synthetic extraction results after the frontend patch. The tests exercise sequential API requests against isolated SQLite; no concurrent write guarantee follows.


## 3. Refined scope: controlled scenario evaluation

The Part II protocol specified twenty real meeting discussions. The team reported
that historical meeting records were unavailable. Part III first revised
the source of the evaluation corpus while retaining the original measurement
targets. After the first annotation round, the team chose to revise the
free-text agreement gate as documented below and in
`10-controlled-evaluation-protocol.md`. The original Part II
document is retained as a historical design artifact.

The new scenario set contains 20 AI-authored fictional discussions (10 English,
10 Chinese; six sentence units each), separate from the earlier development
fixtures. It covers explicit decisions, proposals, unresolved questions,
conditional statements, negation and revisions. It was authored before its first
extraction run and must be independently labeled by two team members before
scoring. It is not a representative sample of actual meetings, and it is not
evidence of real-world performance. Its AI authorship and domain selection limit
external validity. Do not tune the extractor against it before the first score.

### Evaluation questions and acceptance criteria

| PoC | Design question | Evaluation and criterion | Evidence status |
|---|---|---|---|
| 1 — Extraction | Can the extractor identify decisions and their named makers in mixed-language scenarios? | Frozen controlled corpus; revised post-hoc gate: kappa >=0.6 and matched-maker agreement >=0.9; report title/rationale agreement descriptively, adjudicate every disagreement; title and maker P/R >=0.80; optional strict, blinded DeepSeek comparison | GOLD frozen; rule-only and rules–LLM comparison completed; original agreement gate failed; revised gate passed; retain rules under the original algorithm-adoption criteria |
| 2 — Lifecycle | Does the approval gate preserve settled decisions and attach execution to the approved point? | Sequential API tests plus manual browser scenario; reject draft verdict and changes to approved chain; select earlier submitted point | API tests passed; first browser/API acceptance passed for this invariant |
| 3 — Dependencies | Can users create valid execution dependencies without persisting cycles? | Sequential API tests plus manual browser scenario; reject cycle/duplicate/cross-scope edges; verify derived task states after adding/deleting edges and task completion | API tests passed; first browser/API acceptance passed for this invariant |
| 4 — Human gate | Does assisted review reduce time while preserving output quality? | Paired manual entry vs system review using ten candidates, timing includes corrections; compare P/R and gate rates; target >=50% saved | Study prepared; exploratory participant-reported timing only; quality and formal paired study not verified |
| Optional E2E | Can the workflow produce complete decision records no slower than minutes? | Newly organized ten-minute role-play discussion; same transcript and gold reference for both groups; compare total time, FP and FN | Not conducted |

The model service was available for run R01. All 20 discussions were
processed by both pipelines. Monetary cost was not measured. The optional
fresh role-play discussion remains a separate, unperformed exercise.

### First-round annotation results and method revision

The team executed the original agreement command on 15 December 2026 after
two independent annotation exports (R01 and R02). The following values are
from the team's supplied first-round program output. This is one annotation
round; no second independent annotation round is claimed. Subsequent extraction results are reported separately below.

| Measure | Count / denominator | Result | Original gate | Original outcome |
|---|---:|---:|---:|---|
| Decision-presence agreement | 99/120 | 82.50% | Descriptive | — |
| Cohen's kappa | 120 fixed units | 0.6094234346 | >=0.60 | Pass |
| Title agreement | 10/30 matched pairs | 33.33% | >=90% | Fail |
| Rationale agreement | 23/30 matched pairs | 76.67% | >=90% | Fail |
| Named decision-maker agreement | 28/30 matched pairs | 93.33% | >=90% | Pass |

Both annotators labeled 30 units positive and 69 negative; 13 were positive
only for A and 8 only for B. Unmatched entities: 14 for A and 8 for B.
There were 45 disagreement units, including 21 disagreements on presence
and 24 other entity/field/span differences. The original output reported
`threshold_met: false`.

- Corpus SHA-256: `8099707d22c7242799aa9023b412a92362e8f378dc875766bc3dda000620d8b6`
- Annotation A canonical SHA-256: `00567088cc2ea0df124a046a4b02f0977708c6cda2084f3962ee83bfad71c0d0`
- Annotation B canonical SHA-256: `c338c8888d238621e26c08475a85199b0dd48d9840300b81bae4af415602c44d`

**Post-hoc methodological revision (controlled-adjudication-v2).**
Exact normalized free-text agreement is sensitive to wording, omitted
modifiers and punctuation, and does not establish semantic equivalence.
Low exact agreement may also reflect substantive differences in decision
scope or evidence; the observed disagreement cannot be attributed entirely
to wording. The revised controlled-corpus gate retains kappa >=0.6 and
matched decision-maker agreement >=0.9. Title and rationale agreements
remain reported, but no longer prevent freezing after documented human
adjudication. Every one of the 45 disagreement units requires a reason
and the adjudicator must review all 120 units, using only the source
and the labeling guide, not extractor outputs.

Applying the revised criteria to the same first-round results permitted
adjudication and freezing. The R01 report records successful validation of
the revised gate and written adjudication reasons for all 45 disagreement
units. The original threshold still failed. This decision was made after
seeing the agreement results, so it is exploratory and does not demonstrate
a pre-specified validation success. Exact-match algorithm title/maker P/R
targets and all other extraction metrics remain unchanged. Preserve
`agreement.json`, the original A/B exports, and the separately generated
`agreement-revised.json`. The completed GOLD and freeze records were retained by the team. The
frozen reference contains 26 decisions across 120 fixed units.

### Controlled extraction results — completed

**Question.** Can the local rule-based extractor reliably identify decisions and named decision-makers in a mixed-language controlled corpus, and does an external LLM improve the relevant quality measures sufficiently to replace the default extractor?

**Method.** The two pipelines received the same 20 fictional discussions (10 English, 10 Chinese; 120 fixed sentence units) and were scored against the same frozen adjudicated reference of 26 decisions. The reference includes 11 nonempty rationale fields and 8 explicitly named decision-makers. The team completed the standalone rule-only run RULES01 before the comparative run R01. The comparative scorer used the existing heuristic one-to-one alignment and normalized exact-value field matching. Metrics below are micro-aggregated across discussions. The run used anonymized pipeline identifiers until interpretation was recorded; the experiment organizer already knew the standalone rules result, so the comparison was not fully independently blinded.

**Traceability.** Run `R01`; frozen reference SHA-256 `c412f9c3597f950f7e33ed05df0204151816ccf03b44446d5af867dcd6e6756d`. Reveal timestamp `2026-12-17T02:24:47.108375+00:00` (UTC). Evidence: `eval/controlled_workspace/runs/R01/extraction-report.md` and `revealed-results.json`; preserve `blind-scores.json`, `blind-interpretation.json`, the freeze lock and original annotations as well. The API request specified `deepseek-chat`; the runtime metadata recorded `deepseek-flash` as the actual returned model identifier. Results are attributed to this observed service configuration, not to an assumed model version.

| Metric | Rules | DeepSeek | Predefined field target (>=80%) |
|---|---:|---:|---|
| Detection precision | 100.00% | 78.79% | Descriptive |
| Detection recall | 50.00% | 100.00% | Descriptive |
| Detection F1 | 66.67% | 88.14% | Descriptive |
| Title precision | 84.62% | 39.39% | Rules: pass; LLM: fail |
| Title recall | 42.31% | 50.00% | Rules: fail; LLM: fail |
| Rationale precision | 88.89% | 43.75% | Descriptive |
| Rationale recall | 72.73% | 63.64% | Descriptive |
| Named maker precision | 80.00% | 88.89% | Rules: pass; LLM: pass |
| Named maker recall | 100.00% | 100.00% | Rules: pass; LLM: pass |

Neither pipeline met all four predefined title/maker precision and recall targets. The rule engine met three of four, and the LLM met the two maker targets but failed both title targets.

| Detection and provenance | Rules | DeepSeek |
|---|---:|---:|
| True positives | 13 | 26 |
| False positives | 0 | 7 |
| False negatives | 13 | 0 |
| Predicted decisions | 13 | 33 |
| Wrong title among aligned records | 2 | 13 |
| Wrong rationale among aligned records | 1 | 9 |
| Wrong maker among aligned records | 2 | 0 |
| Exact source-span matches | 0 | 26 |
| Predictions grounded in a source substring | 13/13 | 33/33 |

Field-error counts concern aligned records and do not include the unmatched entities as additional field errors. Field precision and recall nevertheless account for predicted and reference nonempty field denominators. Grounding means the quoted text occurs in the source, not that the extracted interpretation is correct.

### Operational observations

| Measure | Rules | DeepSeek |
|---|---:|---:|
| Successful discussions | 20/20 | 20/20 |
| Failed discussions | 0 | 0 |
| Attempted external calls | 0 | 20 |
| Mean successful extraction time (ms) | 0.092 | 1110.841 |
| Reported prompt tokens | N/A | 3999 |
| Reported completion tokens | N/A | 2451 |
| Reported total tokens | N/A | 6450 |
| Usage reported | N/A | 20/20 |
| Filtered candidates | 0 | 0 |

The external pipeline met the one-call-per-discussion cap. These elapsed times reflect the observed extraction runs, including API latency for the external pipeline, rather than end-to-end application latency. No monetary cost was measured.

### Error analysis and design implications

The rule engine was conservative: it produced no false positives on this corpus but missed half the adjudicated decisions. DeepSeek recovered all 26 reference decisions, increasing detection F1 by 21.47 percentage points, but introduced seven false positives. Its lower exact-match title precision and rationale precision indicate a greater need for human field review. Normalized exact-value mismatch may represent either a wording difference or a substantive error; the aggregate counts alone cannot distinguish them.

The per-discussion scores show that DeepSeek's seven false positives were concentrated in D03 (2), D05 (3), D12 (1) and D14 (1); D05 and D14 had no adjudicated decisions. The rule engine's 13 missed decisions were distributed over 12 discussions. These observations identify cases for further review, rather than establishing the linguistic cause of every error without examining the raw predictions.

**Adoption decision: RETAIN_RULES.** The originally specified algorithm-adoption rule requires at least one of the four title/maker precision and recall measures to improve, none to decrease, all four LLM measures to reach 80%, no failed discussions and at most one attempted call per discussion. The LLM failed the unchanged decision rule because title precision decreased, and title precision and recall were below 80%. Accordingly, keep rules as the default local extraction mechanism and retain optional LLM-assisted candidate generation subject to human verification, privacy and operational constraints. The LLM's improved detection recall supports investigating a supplementary review path, but a hybrid method has not been evaluated here. Continue to allow users to add missing decisions manually. Retaining rules is a comparative design choice under the existing criteria, not evidence that the default satisfies all quality requirements.

**Validity and next iteration.** The AI-authored controlled corpus and earlier constructed development fixtures differ; their F1 scores cannot be interpreted as a longitudinal performance decline. The controlled corpus is small and does not represent actual meeting distributions. The first-round annotation-gate amendment was made after observing agreement; it did not alter the algorithm-quality thresholds. The comparison used one observed external-model run, and the scorer was not fully independently blinded. Future work should analyze the observed errors, improve extraction and source-span normalization, assess semantic field equivalence as an additional separately defined metric, and validate any resulting changes on fresh unseen data. Preserve this first controlled comparison as the reference run; tuning against its examples makes them development data.

### Browser/API acceptance — first run completed

The team supplied the Codex automated browser acceptance record for 17 December
2026 (Asia/Shanghai), using Chrome 159.0.8154.58, the running frontend and local
backend, and a dedicated project (ID 8). The recorded base commit was
`4e2e7c64b3af565b19e1ff204977045b3af411fd`; the tested working tree included
uncommitted Part III changes, so the base commit alone does not identify the
tested source. No existing project data were reset. All 21 original screenshots
and the supplied reports are retained in
`evidence/browser-acceptance-initial/`.

| User-facing acceptance item | Initial result | Evidence |
|---|---|---|
| Import and extract | Pass | 01 |
| Human confirmation and decision provenance | Pass | 02–03 |
| Repeat extraction without duplicates | Pass | 04 |
| Draft verdict rejection, chain revision and submission | Pass | 05; API 400 |
| Supervisor approves earlier node and annotates | Pass | 06–07 |
| Approved chain and historical-node locking | Pass | 07; API 400 |
| Tasks attached to approved node | Pass | 08; API scope check |
| Topological order and computed waiting state | Pass | 09–10 |
| Cycle, duplicate and self-edge rejection | Pass | 11; API 409 |
| Completion propagates readiness | Pass | 12–13 |
| Removing edge updates readiness | Pass | 14–15 |
| Supervisor read-only view, project isolation, localization and refresh | Fail (localization only) | 16–21 |

**Initial result: 11/12 checklist items passed.** G06 passed, but U01 failed.
The candidate field labels, pluralized import message, status labels, and
cycle error exposed untranslated strings. The graph displayed lifecycle status
rather than both lifecycle and computed readiness; its underlying readiness
calculation was correct. The evidence demonstrates the observed workflow and
data behavior in the tested local configuration, not authentication,
concurrency safety, or deployment readiness.

**Refinement following acceptance.** The presentation-layer patch completes
the missing English and Chinese messages, translates known dependency errors,
allows field labels and values to wrap, and shows lifecycle and computed
readiness separately in the topology graph. Dependency checks are described as
deterministic rather than AI inference. The patch does not alter API contracts,
stored records, extraction, approval or dependency algorithms. The dictionary
and source-syntax checks passed in the reconstructed source overlay. The team
subsequently ran the local dictionary regression, ESLint and Vite production
build successfully. The original failure and screenshots are retained unchanged.

### Targeted U01 regression — completed

On 17 December 2026 (Asia/Shanghai), the team ran the automated browser
regression `PartIII-U01-Regression-20261217-112126` against the live local
frontend and backend using Chrome 159.0.8154.58, with the localization patch
applied to the existing working tree. The recorded base commit remained
`4e2e7c64b3af565b19e1ff204977045b3af411fd`; this is not a clean final-release
commit. The regression ran from 11:21:26 to 11:21:44 according to its
recorded timestamps. This is automation execution time, not participant
task-completion time.

| Regression scope | Actual result | Screenshot(s) |
|---|---|---|
| Candidate fields and confirmation labels in both languages | Pass; source and values unchanged | 01–02 |
| Task lifecycle labels and readiness after refresh | Pass, EN/ZH | 03–04 |
| Import notices in a dedicated temporary project (ID 10) | Pass, ZH/EN | 05–06 |
| Topology graph with lifecycle and readiness labels | Pass, EN/ZH | 07, 09 |
| Attempt to add B → A to the existing A → B graph | Rejected in both languages; appropriate errors | 08, 10 |
| Supervisor progress display | Pass; synchronized and read-only | 11–12 |
| Final locale, project and persistent task/edge state | Pass | 13 |
| First-run evidence integrity | Pass; reported before/after hashes identical | observations.json |

**U01: PASS (14/14 recorded assertions, including evidence integrity).**
The reported before/after API snapshots for project 8 are identical; one
confirmed candidate is preserved, task 11 is COMPLETED/DONE, tasks 12 and 13
are OPEN/READY, and the only dependency is 11 → 12 with no cycle. The
temporary import project contained two discussions and two candidates.
An earlier temporary project (ID 9) was retained rather than deleted.
No change to the frozen extraction evaluation was required.

**Consolidated acceptance: 12/12 original checklist items have passing
evidence across the initial run and targeted U01 regression.** This is not
a second full 12-item end-to-end execution. The initial 11/12 result remains
in the audit record.

Local build and static verification supplied by the team:

- Localization regression: 286 matching dictionary keys, 259 required keys;
  interpolation, plural forms and graph label wiring passed.
- ESLint: completed without reported findings.
- Vite 8.3.3 production build: 37 transformed modules, completed in 324 ms
  (observed build time, not application response time).

**Residual limitation.** Existing transient notices are not guaranteed to
be retranslated in place on a live locale switch. The targeted test requires
newly triggered notices and errors in each locale to be correct. The report
describes the previous error as retaining its language, whereas the
structured field `english_cycle_error_after_live_zh_switch` is empty;
that particular in-place error behavior is not independently established.
Both newly triggered cycle-error cases passed. Live retranslation of
already displayed messages remains an optional UI enhancement, not a
validated capability. This does not invalidate the stated regression scope.

Evidence: `evidence/browser-acceptance-u01-regression/U01-回归报告.md`,
`observations.json`, and 13 screenshots; the earlier evidence directory
remains unchanged.

### Human verification — reduced scope

The earlier protocol specified a paired ten-candidate review study, output
quality comparison, and a 50% time-saving target. Four isolated study projects
were prepared successfully. The organizer later reported 18 minutes for
manual entry and 13 minutes for assisted review, corresponding to a nominal
27.78% reduction, below the target. The timing is self-reported and no
completed output snapshots, candidate-level review counts, or independent
quality scoring were supplied. In view of the team's decision to stop this
study, these times are recorded as unverified exploratory observations, not
validated experimental evidence of efficiency. The formal paired study and
fresh-minutes comparison remain uncompleted. The design does not claim a
measured efficiency benefit at equal output quality. Future work should retain
actual timed sessions and final outputs, evaluate missing-decision correction
costs, and report quality together with time.

## 4. Reproduction and evidence

Earlier development comparison remains reproducible from the project root:

```bash
python eval/run_extraction.py --pipeline baseline --out eval/runs/synthetic-baseline.json
python eval/run_extraction.py --pipeline rules --out eval/runs/synthetic-rules.json
```

For the existing controlled workspace, use `eval/controlled_pilot/README.md`.
Do not prepare the corpus again. Run `python eval/controlled_pilot/pilot.py
agreement --out eval/controlled_workspace/agreement-revised.json` to retain
both acceptance decisions. The extraction runner is blocked until the
active gate is met and the completed, adjudicated GOLD is frozen.

The controlled scenario source files, original human annotations, adjudicated
reference and actual extraction results are separate evidence from the prior
fixture runs. R01 is completed and the actual results are reported above.
The first browser/API acceptance and targeted U01 regression are recorded in
Section 3, with their respective original evidence directories. All 12
original checklist items have passing evidence across these runs. A formal
human-efficiency experiment and fresh-discussion comparison are not established
by the supplied evidence.


## 5. Post-defence evidence scope and final-source retest

The archived A/B reproduction and final-source C retest are described in `04-poc-evaluation-addendum.md` and `12-design-rationale-post-defence.md`. C passes the same nine cases and its own 56 backend tests; no new external-model or user experiment. Existing results are auxiliary technical and implementation evidence, not measured superiority over alternative designs. See `evidence/final-source-verification/`.

## 6. V6 alternative-design PoCs and consistency audit

See `13-design-alternative-poc-EN.md` (and the CN counterpart) for the three new comparisons, rationale and implications. Re-execution reproduced the entire recorded result JSON. The rule-development rerun also reproduces the detection and field metrics. Its Git archive fixture uses CRLF; normalising CRLF to LF reproduces the historical SHA-256. Keep the original files and do not confuse this with the untracked R01 frozen workspace. See `14-final-consistency-audit.md` for current scope and raw rerun outputs.
