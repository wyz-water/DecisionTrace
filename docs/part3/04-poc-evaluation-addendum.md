# PoC tooling addendum — revised evaluation scope

The previous real-meeting evaluation tooling is retained if installed, but
the active Part III plan now uses `10-controlled-evaluation-protocol.md` and
`eval/controlled_pilot/`. Historical meeting data is unavailable according
to the team. The new module includes 20 fictional AI-authored scenarios, with
120 fixed units and no prefilled human labels. It is not a claim of a real
pilot or independent human-authored corpus.

The separate controlled tool directory preserves the earlier workflows for
annotation, agreement, freezing, blind scoring, gate counts, timing analysis
and report generation. The controlled corpus is explicitly tagged in its
manifest and generated extraction report. The self-tests use temporary
synthetic fixtures and mocked model calls; no actual controlled scenario
extraction scores, live LLM calls or participant observations have been made
in this generation session. See `eval/controlled_pilot/verification-log.txt`.

The original development fixture metrics and sequential backend API PoCs
remain in `04-poc-evaluation.md`. Actual controlled extraction scores and
participant observations must be recorded after execution, without conflating
them with either development results or self-test outputs.
