"""Reproducible extraction PoC. No real meeting data or network needed for rules.

Examples (from project root):
 python eval/run_extraction.py --pipeline baseline --out eval/runs/synthetic-baseline.json
 python eval/run_extraction.py --pipeline rules --out eval/runs/synthetic-rules.json
 python eval/run_extraction.py --dataset eval/gold/frozen.json --pipeline llm --out eval/runs/real-llm.json
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter
from collections import Counter
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.services.extractor import rule_based_extract, _extract_via_llm, _normalize
from app.services.evaluation import score_type
from baseline_extractor import rule_based_extract as baseline_extract


def fraction(n, d):
    return round(n / d, 4) if d else None


def metrics(tp, fp, fn):
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": fraction(tp, tp + fp), "recall": fraction(tp, tp + fn),
            "f1": fraction(2 * tp, 2 * tp + fp + fn)}


def run(dataset, pipeline, out):
    raw_bytes = dataset.read_bytes()
    records = json.loads(raw_bytes)
    assert isinstance(records, list) and records, "Dataset must be a nonempty JSON list"
    ids = [r["discussion_id"] for r in records]
    if len(set(ids)) != len(ids):
        raise ValueError("Discussion IDs must be unique")
    counts = Counter()
    fields = {}
    errors = Counter()
    rows = []
    timings = []
    for record in records:
        text = record["discussion_text"]
        gold = record["entities"]
        start = perf_counter()
        try:
            if pipeline == "baseline":
                candidates = baseline_extract(text)
            elif pipeline == "rules":
                candidates = rule_based_extract(text)
            else:
                # Deliberately bypass production fallback; failures are NOT
                # scored as successful LLM predictions.
                raw = _extract_via_llm(text)
                if not isinstance(raw, list):
                    raise RuntimeError("LLM unavailable or malformed response")
                candidates = _normalize(raw, text)
                # Retain counts of rejected/ungrounded model responses.
                counts["llm_filtered_candidates"] += len(raw) - len(candidates)
        except Exception as exc:
            rows.append({"discussion_id": record["discussion_id"], "status": "FAILED",
                         "error_type": type(exc).__name__})
            continue
        elapsed = (perf_counter() - start) * 1000
        timings.append(elapsed)
        predicted = [{"type": c["candidate_type"], "fields": c["payload"],
                      "span": c["source_text"]} for c in candidates]
        score = score_type(gold, predicted, "DECISION", text)
        for k in ("true_positives", "false_positives", "false_negatives",
                  "exact_source_matches", "grounded_predictions"):
            counts[k] += score[k] or 0
        errors.update(score["taxonomy"])
        for field, m in score["field_metrics"].items():
            acc = fields.setdefault(field, Counter())
            for k in ("correct_nonempty", "gold_nonempty", "predicted_nonempty"):
                acc[k] += m[k]
        rows.append({"discussion_id": record["discussion_id"], "status": "OK",
                     "elapsed_ms": round(elapsed, 4), "predicted": predicted, "score": score})

    field_summary = {name: dict(m, precision=fraction(m["correct_nonempty"], m["predicted_nonempty"]),
                                recall=fraction(m["correct_nonempty"], m["gold_nonempty"]))
                     for name, m in fields.items()}
    result = {
        "dataset": str(dataset.resolve().relative_to(ROOT)) if dataset.resolve().is_relative_to(ROOT) else dataset.name,
        "dataset_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "pipeline": pipeline, "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "total_discussions": len(records), "successful_discussions": len(timings),
        "failed_discussions": len(records)-len(timings),
        "scope": "Synthetic development fixtures, not an independently annotated pilot" if dataset.resolve() == (ROOT/"eval/fixtures/synthetic.json").resolve() else "User-supplied dataset; provenance must be documented",
        "detection": metrics(counts["true_positives"], counts["false_positives"], counts["false_negatives"]),
        "fields": field_summary, "taxonomy": dict(errors),
        "exact_source_matches": counts["exact_source_matches"],
        "grounded_predictions": counts["grounded_predictions"],
        "mean_elapsed_ms": round(sum(timings)/len(timings),4) if timings else None,
        "llm_filtered_candidates": counts["llm_filtered_candidates"] if pipeline == "llm" else None,
        "cost": None, "rows": rows,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, ensure_ascii=False, indent=2))
    return 0 if len(timings) == len(records) else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT/"eval/fixtures/synthetic.json")
    parser.add_argument("--pipeline", choices=["baseline","rules","llm"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.dataset, args.pipeline, args.out))
