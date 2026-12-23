# V7 independent final-source verification (E18)

Source: `c37b0b98acdbdc507fbd420b7691df0771e3cc16`; supplied archive SHA-256 `79cd86a88816e15c599bba8572754a9a48348a710a92cef4f21e62186ceffdf6`. The normalized ZIP SHA-256 is `0c6b8402a090c1e36b24e5460af0a119cac9389cfed4f7011a3231f051da00b3`. The original bytes of all files are retained; only the archive wrapper and ZIP metadata are normalized for the historical script. See `manifest.json`.

Actual outputs: `backend.txt`, `probe.json`, `i18n.txt`, `results.json`, `poc.txt`. All historical observations are retained separately. Run on a disposable checkout after installing tested backend dependencies. Commands below use the existing scripts without altering application code.

```powershell
# From repository root, environment activated
cd backend
python -m unittest discover -s tests -v
$env:PYTHONPATH = (Get-Location).Path
python ../docs/part3/evidence/final-source-verification/probe.py
cd ..
node scripts/check_i18n_acceptance.mjs
# Use a separate directory or paths for all outputs
python docs/part3/evidence/v7-final-verification/normalize_archive.py 'D:/DecisionTrace-main (2).zip' D:/DecisionTrace_flat.zip
python docs/part3/evidence/design-alternative-poc/run_poc.py D:/DecisionTrace_flat.zip --out D:/DecisionTrace_new_results.json
```

No claim of new browser, build/lint, R01, concurrent-safety or user-effect study. Do not overwrite historic JSON or reuse this snapshot's results as evidence of any later code revision.
