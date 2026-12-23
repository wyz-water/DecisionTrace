# AI tools reflection

ChatGPT and Claude Code assisted requirements/design drafts, implementation and test tooling. Codex assisted real-browser/API verification and demonstration. DeepSeek is an optional runtime candidate extractor and was evaluated in historical R01. Python, unittest, HTTPX and npm are ordinary engineering tools, not AI models.

Why use AI: accelerate bounded implementation and verification in a four-person course project. Useful outputs include explicit invariants, tests and structured documentation. However, the original project gave excessive attention to implementation outcomes and generated a synthetic corpus without first establishing the core evaluation question. A grounded source span does not prove semantic correctness. The team retains human confirmation, tests and raw evidence, and distinguishes synthetic diagnostics from user value. The final archive was checked without modifying application source or calling a live model. A full autonomous harness, measured productivity improvement and production reliability are not established.

V7 latest verification and PR #50 rationale: `15-v7-final-verification.md`; historical and latest evidence are versioned separately.
