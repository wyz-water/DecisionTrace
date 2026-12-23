# Refined design

**Version note (V7):** historical checks in this document refer to `5d1edab` or earlier. Latest archive `c37b0b9` was retested separately: 66/66 backend, 9/9 targeted, 292 matched and 265 required locale keys; E15–E17 outcomes reproduced. See [E18](15-v7-final-verification.md). No fresh browser, build, R01 or user study.


This document updates the Part II design in `../design/architecture.md`, `data-model.md`, `api-spec.md` and `requirements-changelog.md`. Those documents remain the historical baseline. This describes the actual revised prototype, not an assertion that the production system has been built.

## 1. Logical architecture

```mermaid
flowchart LR
    Student[Student group] --> Intake[Discussion intake]
    Intake --> Extract[Rules / optional LLM]
    Extract --> Candidate[Candidate and original payload]
    Candidate --> Review[Human review]
    Review --> Decision[Confirmed decision]
    Decision --> Chain[Decision chain and discussion]
    Chain --> Submit[Submission gate]
    Submit --> Verdict[Supervisor selection]
    Supervisor[Supervisor] --> Verdict
    Verdict --> Task[Tasks bound to approved node]
    Task --> Graph[Dependency graph and validation]
    Graph --> Board[Derived execution board]
    Board --> Supervisor
    Intake --> Candidate
    Review --> Audit[Review and verdict timestamps]
    Verdict --> Audit
```

Students and supervisors are **workflow roles in the interface**, not authenticated principals in this build.

## 2. Technology architecture

```mermaid
flowchart TD
    UI[React / Vite bilingual UI] -->|HTTP JSON| API[FastAPI routes / Pydantic schemas]
    API --> Services[Extraction / graph / evaluation services]
    API --> ORM[SQLAlchemy ORM]
    ORM --> DB[(SQLite)]
    Services -->|Only when explicitly enabled| Model[DeepSeek API]
    Tests[unittest + HTTPX TestClient] --> API
    Runner[Offline evaluation CLI] --> Services
```

## 3. Deployment architecture: implemented local prototype

```mermaid
flowchart LR
    subgraph Local["Local workstation — trusted demonstration environment"]
      Browser[Browser] -->|localhost:5173| Vite[Vite dev server]
      Browser -->|127.0.0.1:8000| API[Uvicorn / FastAPI]
      API --> File[(SQLite file)]
    end
    API -.->|Optional HTTPS; explicit opt-in| DS[External DeepSeek]
```

The prototype has no public deployment or trial account. Keep it bound to localhost; do not expose it on an untrusted network. Production target (not implemented): HTTPS reverse proxy/static assets, authenticated API service, managed relational database, migrations, backup and observability. Secrets belong in deployment environment variables. Model processing of real discussions requires consent and appropriate privacy review.

## 4. Lifecycle and invariants

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Submitted: submit
    Submitted --> Submitted: add revision / resubmit / hold or reject node
    Submitted --> Approved: select a node
    Approved --> Approved: annotate / execute
```

- The stored `submitted_at` gates verdicts; a pure annotation remains allowed without a verdict.
- A chain is settled if any node has `teacher_status=APPROVED`. Approving an older point remains allowed. All nodes of a settled chain reject the generic PATCH; adding revisions and further verdicts remain prohibited.
- Other pending or held points become rejected on approval, consistent with the existing implementation; untouched drafts retain their status.
- Task creation requires approval. Omitted `decision_id` resolves to the selected node. An explicitly specified node must belong to the chain and be approved.
- Edges are directed BLOCKS links between tasks of the same chain/project/approved decision. Reject duplicates, self-edges and a path that closes a cycle. Delete and recompute on read. Cross-decision edges are not supported.
- Completed task status is terminal in this prototype. Other status changes remain flexible so the board can report real out-of-order execution. Reopening requires a later controlled workflow.

## 5. Data-model delta

| Entity | New fields | Meaning |
|---|---|---|
| Candidate | `original_payload`, `extraction_method`, `reviewed_at` | Original proposal, actual backend (`rules`, `llm`, `fallback_rules`), terminal review time |
| Decision | `source_candidate_id`, `verdict_at` | Trace to the confirmed candidate and time of verdict |
| Execution response | `project_id` | Scope for dependency editing |

The SQLite migration is additive and nullable. Existing rows retain NULL where original information cannot be reconstructed; no fabricated audit history. `Candidate.payload` remains editable while pending. Actor identity is not verified. Back up existing databases before upgrading.

## 6. Design alternatives and rationale

| Decision | Alternatives | Chosen rationale / validation |
|---|---|---|
| Approval gate and locking | UI-only checks; fully materialized state machine | Server-side validation on existing derived chain state; 3 regression cases test draft, locked history, older selected node |
| Dependency management | Preseeded links only; arbitrary cross-project edges | Editable decision-local DAG; existing topological algorithms are reused; tests cover duplicate, self, cycle, cross-chain, add/remove |
| Source provenance | Overwrite candidate; append complete event stream | Store original payload and link confirmation to candidate; simpler than event sourcing for local prototype; legacy gaps remain |
| Extraction | Always use LLM with key; rules only; explicit LLM mode | Rules default, deliberate LLM activation plus fallback; source validation; synthetic comparison is preliminary and does not establish LLM superiority |
| Derived graph | Persist readiness; compute on read | Avoid stale derived state in small projects; retain computed-on-read pending performance measurement |
| Authentication | Client-side roles; actual RBAC | Existing client role split retained only for trusted demo; RBAC is mandatory before shared deployment |
| Persistence | SQLite; PostgreSQL | SQLite for simple reproducibility; concurrent approvals and edges require DB constraints/transactions and load tests before production |

## 7. API delta

| Endpoint | Behavior |
|---|---|
| `POST /chains/{id}/teacher-action` | Verdict before submission → 400 |
| `PATCH /decisions/{id}` | Settled chain node → 400 |
| `POST /chains/{id}/tasks` | Missing decision defaults to approved node |
| `GET /chains/{id}/execution` | Adds project_id; rejects foreign decision filter |
| `POST /chains/{id}/dependencies` | `{project_id, predecessor_commitment_id, successor_commitment_id, dependency_type:"BLOCKS"}` → 201; duplicate/cycle → 409; invalid scope → 400 |
| `DELETE /chains/{id}/dependencies/{predecessor_id}/{successor_id}` | Removes edge → 200; missing edge → 404 |
| `GET /candidates?decided_by=...&limit=...&offset=...` | Filters before paging |
| `PATCH /commitments/{id}/status` | No reopening a completed task |
| Candidate / decision responses | Expose the new provenance fields |

## 8. Change log since Part II

| ID | Change | Evidence |
|---|---|---|
| R3-01 | Enforce submit-before-verdict, lock approved history, bind tasks to selected point | `test_part3.py` |
| R3-02 | Restore dynamic dependencies and bilingual UI controls | `chains.py`, `ExecutionBoard.jsx`, API tests |
| R3-03 | Fix Chinese negative/rationale patterns; explicit mode and source validation | `extractor.py`, synthetic runs |
| R3-04 | Add candidate provenance, review time and verdict time, preserve original on re-extraction | migration and API tests |
| R3-05 | Filter before pagination, define completed status policy | regression tests |
| R3-06 | Field metrics and fixed-unit agreement, reproducible baseline runner | `evaluation.py`, `eval/` |
| R3-07 | Configurable frontend API URL; clean seed; Part III documentation | README and source |

## 9. Quality attributes

Integrity and traceability have been strengthened at the application layer. Performance is not established beyond small fixtures; filtering candidate JSON before paging loads the matched collection and may not scale. Availability is improved by optional rule fallback, but model outages and timeout behavior need real testing. Security is still a production blocker: identity, project authorization, concurrent mutation, and audit actors remain unverified. The development build is intended for a trusted single-machine demonstration.


## 10. Post-defence rationale and source verification

See `12-design-rationale-post-defence.md` for continuity from the initial concept, rejected alternatives, scope losses and rationale. Final archive 5d1edab was tested without modifying source: 56 backend tests and nine targeted checks passed. The default approved-node query uses first(); the sequential gate is not a concurrent uniqueness guarantee. The submitted_at field is chain-level, not an immutable per-version snapshot. Evidence: `evidence/final-source-verification/`.

## 11. V6 design comparisons and current scope

Versioned log and chain both express the tested trace relations. The current chain stays for integration and scope reasons, not demonstrated superiority. Submission remains live and chain-level; the experimental content guard is not merged. Explicit prerequisites are required for non-linear dependency cases; a prerequisite list is an equivalent representation, while graph visualisation is optional. Graph checks report readiness/order violations, rather than preventing every premature task status update. See E15–E17 in `13-design-alternative-poc-EN.md`.
