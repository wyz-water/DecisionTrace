# Progress toward the production system

## Current state

Local prototype: discussion ingestion, extraction, human review, chain submission and approval, task/dependency editing, computed execution monitoring, backend regression tests and preliminary extraction PoC. There is no production deployment.

| Priority | Work package | Acceptance criterion | Dependency |
|---|---|---|---|
| P0 | Complete browser verification | Local build/lint reported passed; student creates dependency and supervisor observes read-only board | Browser acceptance checklist |
| P0 | Independent evaluation | Frozen controlled scenario corpus, double annotation, raw runs, timed experiments, conclusions | Scenario labeling and participant sessions |
| P0 | Identity and authorization | Authenticated users; per-project membership; only supervisors can issue verdicts; negative API tests | User/role model and consent |
| P0 | Concurrent data integrity | At most one approved node; unique edges; no cycle on concurrent writes | DB transaction/locking design, concurrency tests |
| P1 | Audit completeness | Authenticated reviewer and supervisor identities; immutable events | Identity |
| P1 | Operations | Reproducible deploy, HTTPS, environment configuration, backups/restore, logs and secrets management | Authorization and migrations |
| P1 | Load testing | Agreed latency targets, bounded query costs and task graph stress tests | Representative scale |
| P2 | User trial and refinement | Feedback from multiple student groups, real-meeting validation, measured usability, accessibility improvements | Safe deployed pilot |

Suggested sequencing: first complete acceptance and evaluation on localhost; next implement security and transactional guarantees; then deploy a restricted pilot. PostgreSQL, a reverse proxy and explicit versioned migrations should be assessed against SQLite before any multi-user rollout. The production architecture is a target, not a claim of completion.
