# Agentic development reflection

**Version note (V7):** historical checks in this document refer to `5d1edab` or earlier. Latest archive `c37b0b9` was retested separately: 66/66 backend, 9/9 targeted, 292 matched and 265 required locale keys; E15–E17 outcomes reproduced. See [E18](15-v7-final-verification.md). No fresh browser, build, R01 or user study.


This revision was produced through an AI-assisted repository review and implementation session. The team must review and accept the changes before attributing them as team-authored work.

## Actual workflow in this revision

| Iteration | Design issue / constraint | AI-assisted change | Verification actually performed |
|---|---|---|---|
| 1 | Submission and approval lock were not consistently enforced | Add route guards, default to approved node | Original 40 tests passed; targeted HTTP tests passed |
| 2 | Dynamic task edges were absent from normal workflow | Add create/delete API and bilingual graph editor | HTTP tests verify readiness, duplicate, cycle and scope; frontend build pending |
| 3 | Chinese negative and rationale errors; weak source checks | Refine patterns, explicit extraction mode and grounded LLM candidate normalization | Existing extraction tests and added negative/causal/grounding cases |
| 4 | Original proposal was overwritten | Add nullable provenance columns and migration; link confirmed decision | Candidate edit/confirm/re-extract HTTP test; clean seed run |
| 5 | Detection scores conflated with fields; kappa omitted negative units | Add field metrics and fixed-unit presence kappa; runner | Unit tests and two 20-fixture runs |
| 6 | Submission evidence missing | Add nine Part III artifacts, experiment templates and known limitations | Review against assignment checklist |

The actual AI-generated changes were checked by executing automated tests and offline experiments. No human team review is represented as completed. No independent LLM or participant experiment was performed. Automated test success does not establish correctness of all behaviors, particularly concurrent writes and frontend interaction.

## What worked and what did not

The existing graph and API design made targeted refinement more effective than a wholesale rewrite. Automated tests rapidly exposed regressions and supplied repeatable evidence. The synthetic comparison exposed unresolved decision-maker precision. Offline dependency availability blocked frontend build verification. The AI cannot reconstruct missing real experiment data, individual contributions or classroom feedback.

## Suggested future harness

For each task: record requirement and expected invariant, isolate the change, inspect the diff, run `python -m unittest discover -s tests -v`, run frontend build/lint, replay the frozen corpus, and require team review before merge. Preserve failing tests and raw output; never replace a failed experiment with fabricated success. A full automated CI agent or autonomous harness was not implemented.


## Final reflection and subsequent evidence

The preceding table describes the earlier AI-assisted session, not the current status. Historical team execution subsequently produced R01, browser acceptance, U01 regression, local build/lint and a demo. The earlier E14 archive independently passes 56 backend tests, nine targeted direct-route checks and static localisation. No new model or browser run was performed. The important lesson from defence is to establish the problem and alternatives before implementation or experiments. The synthetic corpus was useful for narrow diagnostics but did not validate the main design value. E13 reproduces known defects and E14 verifies their resolution; neither establishes user benefit. See `12-design-rationale-post-defence.md`.
