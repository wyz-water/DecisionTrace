# DecisionTrace — post-defence technical PoC evidence

Purpose: verify the review-to-execution invariant on actual archived code: a selected decision must remain a stable basis for tasks. This is a course-project engineering check, not a study of real meeting language or supervisor preferences.

A: archived Part II source, DecisionTrace-main.zip (hash in JSON). B: temporary copy with three minimal experimental changes. Both were actually run, with fresh in-memory SQLite databases for each of the 9 checks, using direct FastAPI route functions. Results: A 6/9, B 9/9; both original unittest suites passed 40/40. These counts refer only to the archived source and isolated variant, not the current GitHub version. HTTPException assertions are not live HTTP or authorisation tests.

Files: run_design_poc.py (runner), design_poc_results.json (actual expected/observed values and environment), experimental_refinement.patch (generated source diff), two regression logs. The patch is evidence, NOT a patch to apply blindly to the latest repository. No repository modifications were made. Submission snapshots, concurrent changes, real access controls and usability remain outside the check.

Reproduce with Python and the backend dependencies of the archived project installed:

    python run_design_poc.py path/to/DecisionTrace-main.zip --out results

The script extracts a temporary copy and removes it when finished. It never edits the archive. It requires the same Part II source fragments; do not run it against a newer archive without adapting and reviewing the test. Install dependencies in a disposable virtual environment as appropriate to the archived project; no external model API or credentials are required by the test. The original archive is supplied separately by the team.
