# Progress toward production

Completed: local prototype, design rationale, archived A/B reproduction, historical browser acceptance and targeted localisation correction, final archive verification (56/56 and 9/9, static localisation pass). See the evidence directories. No production service exists.

| Priority | Why / next step | Acceptance evidence |
|---|---|---|
| P0 before shared use | Identity, roles and project access | Authentication and negative permission tests |
| P0 before multi-user use | Atomic verdict and edge writes; uniqueness and concurrency | Concurrent mutation and integrity tests |
| P1 | Controlled reopen and version-specific submission snapshot if required | Explicit revision rules and boundary cases |
| P1 | Compare a strong decision log and optional review; examine equal-quality record effort if continuing | Actual comparable evidence, not assumed benefit |
| P1 | Backup, restore, privacy and operations | Restore drill, consent controls, secure deployment |
| P2 | Database migration and scale | Representative load and migration tests |

Avoid feature expansion until the need is justified. Keep the local prototype in a trusted environment; defer deployment until security and operational prerequisites are met.

V6 E15/E17 establish equivalence in the specified technical cases, not user effects. E16 compares a stricter proposed submission semantics with the existing live semantics. If the team later selects fixed submission, implement persistent manifests and atomic validation before claiming the new policy. Until then retain the live semantics.
