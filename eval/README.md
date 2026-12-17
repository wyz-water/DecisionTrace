# Evaluation assets

`fixtures/synthetic.json` contains 20 constructed development examples, **not** real discussions. `baseline_extractor.py` is an unchanged copy of the original Part II extractor, used only for comparison. `run_extraction.py` evaluates either baseline rules, refined rules, or a strict LLM run (no fallback substitution). `runs/` includes the actual synthetic outputs and backend regression log. `gold/` and `templates/` are for the team's independent pilot. See `docs/part3/04-poc-evaluation.md` for method and limitations.
