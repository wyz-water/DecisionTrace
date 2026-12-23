# Final source verification (E14)

The uploaded Git archive identifies `5d1edab9879a0deb99d006cb750a2bf6061801c4` in its ZIP comment. SHA-256 and the actual Python/dependency versions are in `manifest.json`. The archive was extracted to an isolated directory without applying the V3 experimental patch. No remote repository was accessed. The original archive was not changed.

Why: check whether the three refinements reproduced on archived Part II are already present in the delivered source. The 56 existing tests passed, including negative API cases. The same nine direct-route cases used by the archived experiment also passed. The static localisation check passed (286 matched keys, 259 required keys).

Reproduce from the project root after installing the tested backend dependencies in a virtual environment:

```powershell
cd backend
python -m unittest discover -s tests -v
$env:PYTHONPATH = (Get-Location).Path
python ../docs/part3/evidence/final-source-verification/probe.py
cd ..
node scripts/check_i18n_acceptance.mjs
```

`backend-tests.txt`, `design-cases.json` and `i18n-check.txt` are actual rerun outputs. The backend suite emitted an unclosed SQLite connection ResourceWarning after its successful result; investigate cleanup if continuing development. These checks overlap in coverage; do not add them into a single test count. No frontend build or browser session, external-model call, concurrency or authorisation test was rerun. A chain's submitted_at is a chain-level gate, not a per-version immutable snapshot. The final default task lookup uses first() on approved nodes; the V3 isolated patch checked exactly one. Sequential tests do not guarantee uniqueness under concurrency. No user-value superiority follows from these checks.
