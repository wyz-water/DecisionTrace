# Open issues and risks

| Risk | Status | Impact / mitigation |
|---|---|---|
| No authentication or project-level access control | OPEN — production blocker | Local trusted demo only; add RBAC and negative authorization tests |
| Concurrent approvals or edges | OPEN — production blocker | Application guards are sequential; add transactional constraints and concurrency tests |
| Decision-maker precision below 80% | OPEN | 70% on synthetic set; study collective and conditional language; validate the separate controlled scenario corpus |
| LLM output entails unsupported claims despite grounded span | OPEN | Source validation is necessary but insufficient; use review and real model evaluation |
| LLM network, privacy and cost | OPEN | Default rules, explicit opt-in; consent and budget before sending real text |
| Historical audit fields unavailable | PARTIAL | Old rows remain null; new timestamps and candidate links preserved; actor attribution pending |
| Dynamic dependencies absent | IMPLEMENTED / UI verification pending | API tests pass; local build/lint reported passed; full browser interaction remains unverified |
| Approval bypass and locked-node edits | FIXED in sequential API tests | Concurrent behavior remains open |
| JSON person filter scales poorly | OPEN | Correct paging first, normalize maker field/index if scale requires |
| Graph traversal cost at scale | OPEN | Benchmark dense and long DAGs; consider efficient cycle/read algorithms |
| Completed task reopening | POLICY LIMIT | Terminal status; design controlled reopen if needed |
| Historical meeting records unavailable; scenario external validity | LIMITATION / EVALUATION OPEN | Use declared fictional scenarios with independent human labels; collect actual review timings; real-meeting validation remains future work |
| Frontend build and lint | LOCAL PASS REPORTED | Team reported successful checks after patch; retain logs and complete browser workflow |
| Public deployment and backup | OPEN | Deployment not required if unavailable; document local run, never expose without auth |
| Class feedback, final slides/video, team contributions | OPEN — submission gap | Record actual team review, prepare demo and integrate feedback |
