# Controlled browser acceptance record

Tested version / commit: [team to complete]
Date and tester code: [team to complete]
Browser / locale: [team to complete]
Use a dedicated disposable project. Do not reset existing pilot or demo data.

Record actual observation, pass/fail and screenshot path for each step.
The expected results below are test oracles, not claims that testing occurred.

| ID | Action | Expected result | Actual / status / evidence |
|---|---|---|---|
| L01 | Import a scenario text, extract candidates, review one confirmed decision and reject an incorrect candidate if present | Only confirmed candidate becomes a decision; source is available | Not run |
| L02 | Re-extract the same discussion | No duplicate of an existing candidate | Not run |
| L03 | Create a chain, append a revision, attempt supervisor verdict before submission (API if UI hides action) | Draft verdict cannot be saved | Not run |
| L04 | Submit chain, approve an earlier submitted node as supervisor | Chosen point is approved; eligible other submitted points rejected; chain locked | Not run |
| L05 | Attempt to edit chosen and historical nodes of settled chain | UI disallows or server rejects changes; no change persists | Not run |
| G01 | Create three tasks A, B, C on approved decision | Tasks attach to approved point | Not run |
| G02 | Add A → B and B → C blocking dependencies | Topological execution order; unfinished predecessors cause waiting | Not run |
| G03 | Attempt C → A, duplicate A → B or self-edge | Invalid edges rejected; no cycle saved | Not run |
| G04 | Complete task A | Task B becomes ready if no other blockers; C remains waiting | Not run |
| G05 | Delete B → C | Task C state updates according to remaining dependencies | Not run |
| G06 | Switch to teacher progress view and another project | Correct approved task board; teacher view is read-only; project-scoped records | Not run |
| U01 | Switch English/Chinese; refresh and revisit workflow | Both locales and selected data render correctly | Not run |

For any failure, preserve the screenshot and exact action, report the observed
behavior, and rerun the affected test after a documented fix. UI/API coverage
does not establish authentication or concurrent-write safety.
