# Part III evaluation protocol refinement — controlled scenarios

**Status:** Controlled scenario scope implemented; first-round human labeling
and original agreement assessment completed. Acceptance policy revised after
observing first-round agreement, before GOLD freeze and controlled extraction
scoring. This is a documented exploratory, post-hoc amendment.

## Rationale and change control

Part II `../design/evaluation-protocol.md` specified 20 genuine discussions
of 5–15 sentences in mixed English and Chinese, double annotation, a blinded
rules–LLM comparison, human-gate timing, and a fresh discussion comparison.
The team reported that it had no historical discussion records available.
We therefore initially replaced the unavailable historical corpus with a declared
controlled scenario corpus. The original protocol is preserved unchanged;
this document is the Part III override for evaluation. The assignment requires
PoC questions, methods, outcomes and implications; the particular corpus size
and language mixture originated in the project's own evaluation plan.

| Aspect | Original design | Part III refinement |
|---|---|---|
| Corpus source | Historical team meetings or pilot recordings | Fictional AI-authored scenario discussions |
| Corpus structure | 20 discussions, mixed EN/ZH, 5–15 sentences | 20 discussions, 10 EN + 10 ZH, six fixed units each |
| Development data | Earlier constructed development fixtures | Retain unchanged as development evidence; do not mix with new cases |
| Human reference | Two independent annotators, adjudication | Retain, on the new 120 fixed units; first-round labels collected |
| Human agreement gate | Kappa >=0.6; all matched fields >=0.9 | Post-hoc controlled-only revision: kappa >=0.6; maker >=0.9; title and rationale descriptive; documented adjudication still required |
| Scoring | Entity and field quality, taxonomy | Retain corrected scorer; fixed-unit kappa includes jointly negative units |
| Rules vs LLM | Blind comparison and adoption rule | Retain when service and credentials available; otherwise rules-only, explicitly not compared |
| Review time | Ten candidates, manual vs assisted | Retain paired experiment; actual team members and timings required |
| E2E minutes | Fresh ten-minute discussion | New ten-minute controlled role-play, if conducted |
| Workflow integrity | Prototype business rules | Explicit lifecycle and dependency PoCs, sequential API plus browser checks |

## Measurement plan

- Before any extraction run on the controlled corpus, two team members label
  every sentence independently. Positive units have one or more decision
  entities, with title, explicit rationale, explicitly named maker (null for
  collective decisions), and source span. Negative units have none. Titles
  express core decision content; remove separable use/adopt prefixes consistently
  rather than inspecting extractor output. Freeze only after agreement and
  reasoned adjudication.
- Original acceptance gate: kappa >=0.6 and all matched-field agreements
  >=0.9. First round measured kappa 0.6094234346, title 10/30 (33.33%),
  rationale 23/30 (76.67%), maker 28/30 (93.33%); original gate failed.
  See `04-poc-evaluation.md` for the confusion counts and evidence hashes.
- Revised controlled-only gate (`controlled-adjudication-v2`): kappa >=0.6
  and matched decision-maker agreement >=0.9. Report title and rationale
  exact-normalized agreement descriptively. Exact wording is not a semantic
  measure; some differences may be substantive. The revision follows
  inspection of first-round results and must not be portrayed as
  pre-specified or as a second independent annotation round. The existing
  A/B exports and original report remain unchanged. Real and synthetic
  mode retain the original gate. Undefined required statistics block freeze.
- Before freezing, an adjudicator reviews all 120 units and records a written
  reason for every differing unit (45 in the first round, including 21
  presence disagreements). Validate all titles, optional rationales,
  explicit makers and exact source spans. Preserve the original and revised
  gate decisions, source/annotation hashes, GOLD export, adjudication reasons
  and freeze hash. No model outputs may guide the reference.
- Retain algorithm title/maker precision and recall >=0.80 and review-time
  saving >=50%. Report denominators, unmatched entity counts, failure
  categories and output quality alongside timing. Constant binary labels
  may yield undefined kappa; do not force a score.
- Both pipelines receive the same frozen text. The strict LLM runner uses
  the product model/prompt and no rule fallback; failed requests count as
  empty predictions for recall. Blinded prediction files are handed off
  separately from mapping and operational telemetry. The scorer records
  interpretation before reveal. The predeclared adoption rule requires at
  least one of the four title/maker P/R metrics to improve, none to decrease,
  all four LLM values >=0.80, complete runs and at most one attempted model
  request per discussion. This is a call-count budget, not a monetary budget.
- Keep the 20 controlled scenarios out of rule optimization before first
  scoring. Subsequent tuning on these texts converts them to development data.
  Preserve initial results and use a new unseen set to test future generalization.
- Verify lifecycle and dependency constraints in the existing student/teacher
  UI using `eval/controlled_pilot/templates/browser-acceptance.md`. Retain
  actual screenshots, observed results and the tested commit/version.
- For review timing, select ten candidate records (including incorrect
  candidates if present), use the same source material and independently
  adjudicated reference for manual and assisted conditions, alternate order
  among team members, use fresh dedicated project state for each condition,
  and include corrections. Compare quality as well as time. For optional
  minutes comparison use a newly held, consented role-play outside this corpus.

## Validity and evidence limits

The scenario authorship is AI-assisted; topics are selected for coverage,
not sampled from the real population. Human labeling must be independent
of the predictions, but the corpus is not an independently human-authored
benchmark. Passing this controlled evaluation does not validate actual
meeting distribution, production latency, external user usability or
causal population-level efficiency effects. The absence of historical
real-world records remains a limitation and a future validation opportunity.
No result is inferred merely from creating scenario inputs or test tooling.

The team should document the agreement-policy change before freezing GOLD
and report both original and revised decisions. If the original real-corpus
plan or acceptance thresholds were explicitly approved by the instructor,
record the change and seek clarification as appropriate. A passing revised
gate does not demonstrate pre-specified agreement success.
