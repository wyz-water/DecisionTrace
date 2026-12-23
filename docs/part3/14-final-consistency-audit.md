# Final code/document consistency audit — V6

**Version note (V7):** historical checks in this document refer to `5d1edab` or earlier. Latest archive `c37b0b9` was retested separately: 66/66 backend, 9/9 targeted, 292 matched and 265 required locale keys; E15–E17 outcomes reproduced. See [E18](15-v7-final-verification.md). No fresh browser, build, R01 or user study.

Date: 2026-12-23. Scope: supplied Git archive `5d1edab9879a0deb99d006cb750a2bf6061801c4` (SHA-256 `60dec70392df32132fd6dc9f102b92538a841c51e6483f0b0b1d688e51a81681`), V6 CN/EN reports and V5/V6 evidence overlays. No live GitHub access or business-source changes.

## Re-executed evidence
| Check | Observed |
|---|---|
| Backend unittest suite | 56/56; SQLite connection ResourceWarning after success |
| Prior nine direct-route business cases | 9/9 |
| Static localisation | 286 matched keys, 259 required keys; passed |
| Development extraction baseline / refined | TP/FP/FN 14/4/1 and 14/2/1; F1 84.85% and 90.32%; detection, field and taxonomy results match stored records |
| E15 log / chain | 7/7 and 7/7 |
| E16 live / experimental guard | 4/6 and 6/6 under new fixed-content hypothesis |
| E17 total order / prerequisite checklist / actual graph | 2/6, 6/6, 6/6 |
| V6 JSON | Re-execution is identical to the supplied results.json, including manifest |
| R01 | Stored report/reveal metrics consistent with Word; no raw frozen workspace or new API call |
| Fresh frontend build/lint/browser | Not run; offline npm installation failed with ENOTCACHED. Historical results remain distinct. |

Development fixture bytes in archive: `91e54c167702fbe8987992672b862fce92d4fe37690b1501af3be58323c41467` (CRLF); LF-normalised: `a9fe66a6d68dbdf46611f969279aaac77e66fb78a0ec88b8ed95c633debac8fb`, exactly the historical recorded SHA-256. This explains the byte-hash difference for this fixture only; it does not reconstruct R01.

## Mapping and precise scope
- `backend/app/routes/chains.py`: teacher_action enforces chain-level submission, rejects additional verdicts after selection, can target an older node. Other pending/held nodes become rejected; untouched drafts need not. Pure notes remain allowed. `add_chain_task` defaults to the first approved node; an explicitly supplied node must belong to the chain and be approved. Sequential tests do not ensure unique approval under concurrency.
- `backend/app/routes/decisions.py`: generic editing checks settled-chain state; before approval, ordinary edits are allowed and history is recorded. `append_chain_node` locks after approval, not before. The E16 guard is an isolated experiment, not implemented in the delivered application.
- `backend/app/routes/chains.py` and `backend/app/services/graph.py`: dependencies are decision-local, cycle-checked, and readiness is computed from direct prerequisites. `backend/app/routes/commitments.py` permits non-terminal status changes without checking readiness; the execution response reports out-of-order work. Do not describe this as mandatory scheduling or AI-based graph analysis.
- `backend/app/routes/candidates.py` and `backend/app/services/extractor.py`: rules/optional LLM generate candidates; confirmation creates a decision. LLM normalization checks source-span occurrence and field types, not semantic correctness of every field. An editable candidate can contain reviewer-supplied values. A source-supported decision-maker is a review policy, not a backend guarantee.
- `backend/app/models/decision.py`: rationale is nullable; chain append and extracted confirmation may omit it. Manual decision creation requires a nonempty rationale. The proposed five-question rationale convention is a design practice, not a fully enforced schema.
- `backend/app/database.py`: local SQLite; role views are not authorization. The archive's included database was checked read-only and all 11 application tables were empty. Do not commit private populated databases or keys.
- `backend/requirements-tested.txt` records tested direct dependencies (FastAPI 0.128.2, SQLAlchemy 2.0.50, Pydantic 2.13.5); use it for reproduction. The older requirements.txt has other pinned versions; no clean install was verified.
- Stale code comments: `_latest_node` in chains.py still says earlier nodes cannot be approved; `get_chain_execution` refers to "AI checks"; `build_graph_payload` in graph.py mentions a removed snapshot endpoint. These comments are inconsistent with actual behavior. No source comments or executable code are changed by this overlay.

## Document reconciliation
This combined overlay updates the root README, V5 summaries/index/risks/feedback, and V6 alternative reports and evidence. Preserve Part I/II design history and original experiment records. The Word revisions V6 audited CN/EN clarify reproducibility and source support; numerical results, design conclusions and 40/20/20/20 shares remain unchanged. A pre-defence presentation is a historical artifact, not a V6 slide deck.

## Remaining limits
Do not claim real-user superiority, measured time savings, a fresh frontend build/browser test, new R01 run, immutable review snapshots, enforced actor identity or concurrent safety. A strict submission guard and controlled reopening remain optional future design changes; no business patch is necessary merely to match the existing V6 description. Backend connection cleanup should be reviewed. Before submitting, inspect your local `git diff` and `git status`; this audit cannot establish uncommitted local or remote state.

## Reproduction
From a disposable checkout, use the backend tested environment. From backend: `python -m unittest discover -s tests -v`; set PYTHONPATH to backend and run `../docs/part3/evidence/final-source-verification/probe.py`. From project root run `node scripts/check_i18n_acceptance.mjs`, `python eval/run_extraction.py --pipeline baseline --out /path/to/new-baseline.json`, and the analogous `--pipeline rules` command. For E15–E17: `python docs/part3/evidence/design-alternative-poc/run_poc.py /path/to/DecisionTrace_Final_Source.zip --out /path/to/new-results.json`. Original evidence is not overwritten.
