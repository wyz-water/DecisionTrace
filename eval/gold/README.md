# Real meeting gold set — pending

Do not copy the synthetic development fixtures here and call them a real pilot. After obtaining permission and anonymizing the 20 discussions, create `frozen.json` as a list of records with `discussion_id`, `discussion_text` and `entities` (type, fields, exact span). Use `../fixtures/synthetic.json` only as a schema example.

Keep the two annotators' independent labels and adjudicated gold separately; freeze fixed unit IDs including negative units. `fixed_unit_agreement` in the backend evaluation service takes two maps of unit ID to 0/1. Store no personal data or secrets in the public repository.
