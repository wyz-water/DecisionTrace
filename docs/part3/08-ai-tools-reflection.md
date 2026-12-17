# AI tools reflection

Part II's team-reported tool history is preserved in `../design/ai-reflection.md`. It must not be interpreted as proof that the same tools were used in Part III.

In this revision ChatGPT was used to inspect the uploaded code, compare it against the assignment, propose and implement targeted refinements, create regression cases, run the available backend test environment, compare two rules versions on synthetic fixtures, and draft documentation. Python, unittest, HTTPX and npm are ordinary engineering tools rather than AI models.

Strengths observed: navigation of the existing project structure; translating stated design rules into explicit API invariants; generating small testable changes and documenting implementation boundaries. Limitations: synthetic cases are not an independent pilot; generated code is not automatically trustworthy; actual frontend execution was unavailable offline; missing group work and experiment results cannot be inferred; source grounding cannot establish semantic correctness.

DeepSeek is an optional runtime extraction model already present in the Part II design. It was not called during this revision. Its output format and grounding are checked; its quality, latency, cost and comparative suitability still require a real controlled experiment. The team's existing rule-first adoption criterion is retained.

The team should record its own AI tools, prompts/tasks, commits, human review findings and verification outcomes as they occur. Do not claim that a tool, reviewer, experiment or deployment was used when evidence is absent.
