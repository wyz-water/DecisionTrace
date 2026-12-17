# Controlled scenario-based extraction PoC — fictional discussions

Run: `R01`
Frozen dataset SHA-256: `c412f9c3597f950f7e33ed05df0204151816ccf03b44446d5af867dcd6e6756d`
Corpus type: **controlled**

Fixed-unit Cohen's kappa: 0.6094234345939242

| Metric | llm | rules |
|---|---:|---:|
| Detection precision | 78.79% | 100.00% |
| Detection recall | 100.00% | 50.00% |
| Detection f1 | 88.14% | 66.67% |
| title precision | 39.39% | 84.62% |
| title recall | 50.00% | 42.31% |
| rationale precision | 43.75% | 88.89% |
| rationale recall | 63.64% | 72.73% |
| decided_by precision | 88.89% | 80.00% |
| decided_by recall | 100.00% | 100.00% |
| Detection TP | 26 | 13 |
| Detection FP | 7 | 0 |
| Detection FN | 0 | 13 |
| successful_discussions | 20 | 20 |
| failed_discussions | 0 | 0 |

## Human annotation agreement and acceptance policy

Policy: `controlled-adjudication-v2`; timing: `post_hoc_after_first_annotation_round`.
Original all-field threshold met: **False**.
Active threshold met: **True**.

| Field | Exact normalized agreement | Matched pairs | Role in acceptance |
|---|---:|---:|---|
| title | 33.33% | 30 | Descriptive; adjudicate differences |
| rationale | 76.67% | 30 | Descriptive; adjudicate differences |
| decided_by | 93.33% | 30 | Required >=90% |

Normalized exact wording agreement for free-text titles and rationales does not establish semantic equivalence. Retain the original metrics and first-round failure; require human adjudication of every disagreement. This post-hoc rule is not a pre-specified validation success.
Disagreement units reviewed at freeze: 45 (written adjudication reasons required by the validator).

## Error taxonomy

| Error | llm | rules |
|---|---:|---:|
| false_positive | 7 | 0 |
| missed_entity | 0 | 13 |
| wrong_field:decided_by | 0 | 2 |
| wrong_field:rationale | 9 | 1 |
| wrong_field:title | 13 | 2 |

## Operational observations

| Pipeline | Calls attempted | Successful discussions | Mean successful latency (ms) | Reported total tokens | Usage rows | Filtered candidates |
|---|---:|---:|---:|---:|---:|---:|
| llm | 20 | 20 | 1110.841 | 6450 | 20 | 0 |
| rules | 0 | 20 | 0.092 | N/A | 0 | 0 |

Monetary cost is not measured. The adoption budget here is one request per discussion.
Failed requests count as empty predictions for recall; they are not successful runs.
Field scores use normalized exact values after heuristic one-to-one alignment; they are not semantic entailment judgments.

## Protocol decision

**RETAIN_RULES**
- title precision decreased.
- title precision below 80% target.
- title recall below 80% target.

The scenario corpus is AI-authored and separate from the earlier development fixtures. This measures controlled scenario behavior, not real meeting performance. Team annotations and human observations must be independently collected.

The call-count cap is not a monetary budget. Adoption still requires privacy, operational and human review.

## Blind interpretation (before reveal)

Pipeline X achieves 78.79% detection precision, 100% recall and 88.14% F1, whereas Pipeline Y achieves 100% precision, 50% recall and 66.67% F1. Pipeline X eliminates missed decisions but introduces seven false positives. Its title precision is substantially lower. Neither pipeline satisfies all predefined field-quality targets. Exact-match title scoring may penalize semantically equivalent wording. The results suggest a precision-recall trade-off and support retaining human verification. The experiment organizer performed the scoring and had prior knowledge of the standalone rules results; therefore, the comparison is not fully independently blinded.

Human review timing and fresh-minutes baseline are separate experiments; this report does not claim they have been conducted.
Independent human labeling and corpus provenance depend on the team; software validation cannot establish their authenticity.
