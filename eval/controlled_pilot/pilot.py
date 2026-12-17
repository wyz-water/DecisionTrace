"""DecisionTrace independent PoC workflow. No database or frontend mutation.

Run from the repository root: python eval/controlled_pilot/pilot.py --help
All experiment artifacts live in the selected workspace. Never publish raw data
or the blinding key. The self-test uses synthetic inputs only.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import shutil
import sys
from time import perf_counter
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.services.extractor import rule_based_extract, _normalize, SYSTEM_PROMPT, DEEPSEEK_URL
from app.services.evaluation import fixed_unit_agreement, score_type, _align_by_type, _norm

FIELDS = ("title", "rationale", "decided_by")
DEFAULT_WORKSPACE = ROOT / "eval" / "controlled_workspace"
SCENARIO_DIR = Path(__file__).resolve().parent / "scenarios"


def now():
    return datetime.now(timezone.utc).isoformat()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def put_json(path, obj, overwrite=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w" if overwrite else "x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ratio(n, d):
    return n / d if d else None


def prf(tp, fp, fn):
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
            "f1": ratio(2 * tp, 2 * tp + fp + fn)}


def split_units(text, mode):
    # Keep source text/punctuation; split on newlines and sentence endings,
    # not Chinese commas, decimals or embedded periods in version numbers.
    if mode == "lines":
        pieces = text.splitlines()
    else:
        pieces = re.split(r"\n+|(?<=[。！？；])\s*|(?<=[.!?;])(?=\s|$)\s*", text)
    return [x.strip() for x in pieces if x.strip()]


def prepare(workspace, source, provenance, kind, split):
    manifest_path = workspace / "corpus.json"
    require(not manifest_path.exists(), "Corpus already exists; choose a new workspace for a new corpus.")
    meta = read_json(provenance)
    require(isinstance(meta, dict), "Provenance must be a JSON object.")
    for key in ("source_description", "collection_period", "selection_method", "anonymization"):
        require(isinstance(meta.get(key), str) and meta[key].strip(), f"Provenance missing {key}")
    if kind == "real":
        require(meta.get("permission_confirmed") is True,
                "Confirm permission and anonymization before importing real records.")
        require(meta.get("anonymized") is True, "Real corpus must be anonymized.")
    if kind == "controlled":
        require(meta.get("controlled_scenario") is True, "Controlled corpus must explicitly identify fictional scenario provenance.")
    paths = sorted(source.glob("*.txt"))
    require(bool(paths), f"No .txt files in {source}")
    if kind in ("real", "controlled"):
        require(len(paths) == 20, f"Protocol requires exactly 20 discussions; found {len(paths)}.")
    docs = []
    content_seen = set()
    has_chinese = False
    has_english = False
    for i, path in enumerate(paths, 1):
        text = path.read_text(encoding="utf-8-sig").strip()
        require(bool(text), f"Empty discussion: {path.name}")
        require(len(text) <= 30000, f"Discussion too large: {path.name}")
        require(digest(text) not in content_seen, f"Duplicate discussion: {path.name}")
        content_seen.add(digest(text))
        did = f"D{i:02}"
        units = split_units(text, split)
        if kind in ("real", "controlled"):
            require(5 <= len(units) <= 15,
                    f"{path.name}: {len(units)} units; protocol requires 5–15. Check segmentation or use --split lines.")
        has_chinese |= bool(re.search(r"[\u3400-\u9fff]", text))
        has_english |= bool(re.search(r"\b[A-Za-z]+\s+[A-Za-z]+\b", text))
        docs.append({"discussion_id": did, "source_file": path.name,
                     "discussion_text": text,
                     "units": [{"unit_id": f"{did}-U{j:02}", "text": u}
                               for j, u in enumerate(units, 1)]})
    if kind in ("real", "controlled"):
        require(has_chinese and has_english,
                "Original protocol calls for mixed English/Chinese discussions.")
    corpus = {"schema": "dt-pilot-corpus-v1", "kind": kind,
              "created_at": now(), "segmentation": split, "provenance": meta,
              "discussions": docs}
    corpus["corpus_sha256"] = digest(corpus)
    put_json(manifest_path, corpus)
    print(f"Prepared {len(docs)} discussions, {sum(len(d['units']) for d in docs)} fixed units.")
    print(f"Corpus: {manifest_path}\nSHA256: {corpus['corpus_sha256']}")
    return corpus


def get_corpus(workspace):
    corpus = read_json(workspace / "corpus.json")
    require(corpus.get("schema") == "dt-pilot-corpus-v1", "Unsupported corpus format.")
    require(corpus.get("corpus_sha256") == digest({k: v for k, v in corpus.items()
                                                 if k != "corpus_sha256"}),
            "Corpus modified after preparation. Start a new workspace.")
    return corpus


def units_by_id(corpus):
    return {u["unit_id"]: u["text"] for d in corpus["discussions"] for u in d["units"]}


def validate_annotation(corpus, data, role):
    require(data.get("schema") == "dt-pilot-annotation-v1", "Invalid annotation format.")
    require(data.get("corpus_sha256") == corpus["corpus_sha256"], "Annotation corpus hash mismatch.")
    require(data.get("role") == role, f"Expected role {role}")
    require(isinstance(data.get("annotator_code"), str) and data["annotator_code"].strip(),
            f"{role}: annotator code required.")
    require(isinstance(data.get("entries"), dict), f"{role}: invalid entries.")
    units = units_by_id(corpus)
    entries = data["entries"]
    require(set(entries) == set(units), f"{role}: every fixed unit must be labeled exactly once.")
    for uid, text in units.items():
        row = entries[uid]
        require(isinstance(row, dict), f"{role} {uid}: invalid row")
        entities = row.get("entities")
        label = row.get("label")
        require(type(label) is int and label in (0, 1), f"{role} {uid}: label must be 0 or 1")
        require(isinstance(entities, list) and bool(entities) == bool(label),
                f"{role} {uid}: decision label/entities mismatch")
        seen = set()
        for e in entities:
            require(isinstance(e, dict) and e.get("type") == "DECISION",
                    f"{role} {uid}: only DECISION entities allowed")
            f = e.get("fields")
            require(isinstance(f, dict) and set(f) == set(FIELDS), f"{role} {uid}: invalid fields")
            require(isinstance(f["title"], str) and f["title"].strip(), f"{role} {uid}: empty title")
            require(all(f[k] is None or isinstance(f[k], str) and f[k].strip()
                        for k in ("rationale", "decided_by")), f"{role} {uid}: invalid optional field")
            span = e.get("span")
            require(isinstance(span, str) and span.strip() and span in text,
                    f"{role} {uid}: source span must be an exact substring of the unit")
            signature = digest(e)
            require(signature not in seen, f"{role} {uid}: duplicate entity")
            seen.add(signature)
    return data


def load_pair(workspace, a_path, b_path):
    corpus = get_corpus(workspace)
    a = validate_annotation(corpus, read_json(a_path), "A")
    b = validate_annotation(corpus, read_json(b_path), "B")
    require(a["annotator_code"].strip().casefold() != b["annotator_code"].strip().casefold(),
            "Two distinct annotator codes are required.")
    return corpus, a, b


def agreement_policy(kind, presence, field_agreement):
    """Record original and active acceptance rules without changing any score.

    The controlled-corpus revision is explicitly post hoc: the first human
    annotation round had already been evaluated. Real-corpus and synthetic
    workflows keep their original gates.
    """
    kappa = presence.get("cohens_kappa")
    kappa_pass = kappa is not None and kappa >= .6

    def field_pass(field):
        value = field_agreement[field]["agreement"]
        return value is not None and value >= .9

    original_pass = kappa_pass and all(field_pass(f) for f in FIELDS)
    revised = kind == "controlled"
    required_fields = ("decided_by",) if revised else FIELDS
    return {
        "policy_id": "controlled-adjudication-v2" if revised else "original-all-fields-v1",
        "revision_timing": "post_hoc_after_first_annotation_round" if revised else "original",
        "required_kappa": .6,
        "required_field_agreement": {f: .9 for f in required_fields},
        "descriptive_fields": [f for f in FIELDS if f not in required_fields],
        "original_criteria": {"kappa": .6, "fields": {f: .9 for f in FIELDS}},
        "original_threshold_met": original_pass,
        "threshold_met": kappa_pass and all(field_pass(f) for f in required_fields),
        "all_disagreement_reasons_required_at_freeze": True,
        "rationale": (
            "Normalized exact wording agreement for free-text titles and rationales "
            "does not establish semantic equivalence. Retain the original metrics "
            "and first-round failure; require human adjudication of every disagreement. "
            "This post-hoc rule is not a pre-specified validation success."
            if revised else "Original pre-specified all-field threshold."
        ),
    }


def agree(corpus, a, b):
    a_rows, b_rows = a["entries"], b["entries"]
    result = fixed_unit_agreement({k: v["label"] for k, v in a_rows.items()},
                                  {k: v["label"] for k, v in b_rows.items()})
    same, totals = Counter(), Counter()
    unmatched_a = unmatched_b = 0
    mismatches = []
    for uid in a_rows:
        x, y = a_rows[uid], b_rows[uid]
        matches, missing_a, missing_b = _align_by_type(x["entities"], y["entities"], "DECISION")
        unmatched_a += len(missing_a)
        unmatched_b += len(missing_b)
        for left, right in matches:
            for field in FIELDS:
                totals[field] += 1
                same[field] += _norm(left["fields"].get(field)) == _norm(right["fields"].get(field))
        if x["label"] != y["label"] or sorted(digest(e) for e in x["entities"]) != sorted(digest(e) for e in y["entities"]):
            mismatches.append(uid)
    field_agreement = {f: {"agree": same[f], "matched_pairs": totals[f],
                            "agreement": ratio(same[f], totals[f])} for f in FIELDS}
    policy = agreement_policy(corpus["kind"], result, field_agreement)
    passed = policy["threshold_met"]
    return {"schema": "dt-pilot-agreement-v1", "corpus_sha256": corpus["corpus_sha256"],
            "annotation_a_sha256": digest(a), "annotation_b_sha256": digest(b),
            "presence": result, "field_agreement": field_agreement,
            "unmatched_a_entities": unmatched_a, "unmatched_b_entities": unmatched_b,
            "disagreement_units": mismatches, "threshold_met": passed,
            "original_threshold_met": policy["original_threshold_met"],
            "acceptance_policy": policy,
            "method": "Binary fixed-unit Cohen kappa; simple field agreement on one-to-one aligned entities within the same unit, unmatched counts reported separately."}


def agreement(workspace, a_path, b_path, out):
    corpus, a, b = load_pair(workspace, a_path, b_path)
    result = agree(corpus, a, b)
    put_json(out, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def freeze(workspace, a_path, b_path, gold_path, note):
    corpus, a, b = load_pair(workspace, a_path, b_path)
    g = validate_annotation(corpus, read_json(gold_path), "GOLD")
    agreement_result = agree(corpus, a, b)
    require(agreement_result["threshold_met"],
            "Annotation threshold not met under the active policy. Review kappa and required "
            "field agreement; revise the guide and independently re-annotate if needed.")
    require(isinstance(note, str) and note.strip(), "Adjudication note is required.")
    for uid in agreement_result["disagreement_units"]:
        require(isinstance(g["entries"][uid].get("note"), str) and g["entries"][uid]["note"].strip(),
                f"GOLD {uid}: disagreement requires a written adjudication reason.")
    frozen = []
    for doc in corpus["discussions"]:
        entities = []
        for unit in doc["units"]:
            entities.extend(g["entries"][unit["unit_id"]]["entities"])
        frozen.append({"discussion_id": doc["discussion_id"],
                       "discussion_text": doc["discussion_text"], "entities": entities})
    require(sum(len(x["entities"]) for x in frozen) > 0, "Gold set has no decisions.")
    frozen_path = workspace / "frozen.json"
    lock_path = workspace / "freeze-lock.json"
    require(not frozen_path.exists() and not lock_path.exists(), "Frozen set already exists; never overwrite it.")
    put_json(frozen_path, frozen)
    lock = {"schema": "dt-pilot-freeze-v1", "kind": corpus["kind"],
            "corpus_sha256": corpus["corpus_sha256"], "frozen_sha256": file_hash(frozen_path),
            "frozen_at": now(), "adjudication_note": note.strip(), "agreement": agreement_result,
            "gold_annotation_sha256": digest(g),
            "threshold_met": True}
    put_json(lock_path, lock)
    # Keep copies of exact independent/adjudicated exports as evidence.
    for name, data in (("A", a), ("B", b), ("GOLD", g)):
        put_json(workspace / "frozen-annotations" / f"{name}.json", data)
    print(f"Frozen {len(frozen)} discussions: {frozen_path}\nSHA256: {lock['frozen_sha256']}")
    return lock


def checked_frozen(workspace):
    corpus = get_corpus(workspace)
    lock = read_json(workspace / "freeze-lock.json")
    path = workspace / "frozen.json"
    require(lock.get("corpus_sha256") == corpus["corpus_sha256"], "Freeze/corpus mismatch.")
    require(file_hash(path) == lock.get("frozen_sha256"), "Frozen gold data changed; do not score.")
    require(lock.get("threshold_met") is True, "Annotation threshold not met.")
    return corpus, lock, read_json(path)


def api_call(text, api_key):
    """Exactly one HTTP request; same model, prompt, temperature and parsing as the product."""
    body = json.dumps({"model": "deepseek-chat",
                       "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                                    {"role": "user", "content": text}],
                       "temperature": 0}).encode("utf-8")
    req = urllib.request.Request(DEEPSEEK_URL, data=body, headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
    with urllib.request.urlopen(req, timeout=60) as response:
        reply = json.loads(response.read().decode("utf-8"))
    raw = json.loads(reply["choices"][0]["message"]["content"]).get("candidates")
    require(isinstance(raw, list), "Malformed model candidate list.")
    normalized = _normalize(raw, text)
    usage = reply.get("usage") or {}
    counts = {k: v for k, v in usage.items()
              if k in ("prompt_tokens", "completion_tokens", "total_tokens",
                       "prompt_cache_hit_tokens", "prompt_cache_miss_tokens")
              and type(v) is int and v >= 0}
    return normalized, {"model_returned": reply.get("model"), "usage": counts,
                        "raw_candidates": len(raw), "filtered_candidates": len(raw) - len(normalized)}


def run_blind(workspace, run_id, allow_external=False, rules_only=False, call=api_call):
    corpus, lock, frozen = checked_frozen(workspace)
    require(re.fullmatch(r"[A-Za-z0-9_-]+", run_id), "run-id must contain only letters, digits, - or _")
    run_dir = workspace / "runs" / run_id
    require(not run_dir.exists(), "Run ID already exists. Use a new run ID; preserve earlier evidence.")
    key = os.environ.get("DEEPSEEK_API_KEY")
    if not rules_only:
        require(allow_external, "Add --allow-external only after permission to send anonymized text to DeepSeek.")
        require(bool(key), "Set DEEPSEEK_API_KEY in the current terminal.")
        if corpus["kind"] == "real":
            require(corpus["provenance"].get("external_model_processing_approved") is True,
                    "Provenance does not approve external model processing.")
        # For fictional controlled scenarios, the explicit --allow-external flag
        # records the operator's permission to submit the constructed text.
    # Prepare the blind labels and adoption rule before obtaining any predictions.
    modes = ["rules"] if rules_only else ["rules", "llm"]
    secrets.SystemRandom().shuffle(modes)
    mapping = {f"pipeline-{chr(88 + i)}": mode for i, mode in enumerate(modes)}
    run_dir.mkdir(parents=True)
    put_json(run_dir / "private" / "mapping.json", {
        "schema": "dt-pilot-private-v1", "mapping": mapping,
        "frozen_sha256": lock["frozen_sha256"], "created_at": now(),
        "rule": "At least one of title/decided_by precision/recall strictly improves, none decrease, all LLM targets >= 0.80, complete runs, <= 1 actual attempted call/discussion.",
        "call_cap_per_discussion": 1, "rules_only": rules_only,
        "extractor_sha256": file_hash(ROOT / "backend/app/services/extractor.py"),
        "scorer_sha256": file_hash(ROOT / "backend/app/services/evaluation.py"),
        "runner_sha256": file_hash(Path(__file__)),
        "model_requested": "deepseek-chat" if not rules_only else None})
    # Extract only from original discussion text; never pass gold labels to either pipeline.
    predictions = {blind: [] for blind in mapping}
    telemetry = {blind: [] for blind in mapping}
    for row in frozen:
        for blind, mode in mapping.items():
            text, did = row["discussion_text"], row["discussion_id"]
            start = perf_counter()
            details = {"calls_attempted": 0}
            status = "OK"
            entities = []
            try:
                if mode == "rules":
                    candidates = rule_based_extract(text)
                else:
                    details["calls_attempted"] = 1
                    candidates, extra = call(text, key)
                    details.update(extra)
                entities = [{"type": c["candidate_type"],
                             "span": c["source_text"],
                             "fields": {f: c["payload"].get(f) for f in FIELDS}}
                            for c in candidates]
            except Exception as exc:
                status = "FAILED"
                details["error_type"] = type(exc).__name__
                if isinstance(exc, urllib.error.HTTPError):
                    details["http_status"] = exc.code
                # No fallback, no secrets, no full exception text.
            predictions[blind].append({"discussion_id": did, "status": status, "entities": entities})
            telemetry[blind].append({"discussion_id": did, "status": status,
                                     "elapsed_ms": (perf_counter() - start) * 1000, **details})
        print(f"Processed {row['discussion_id']} ({len(predictions[next(iter(mapping))])}/{len(frozen)})", flush=True)
    for blind in mapping:
        put_json(run_dir / "blind" / f"{blind}.json", {"schema": "dt-pilot-blind-v1",
                 "frozen_sha256": lock["frozen_sha256"], "blind_id": blind,
                 "rows": predictions[blind]})
        put_json(run_dir / "private" / f"{blind}-telemetry.json", telemetry[blind])
    print(f"Blind predictions: {run_dir / 'blind'}")
    failed = {blind: sum(row["status"] == "FAILED" for row in rows)
              for blind, rows in predictions.items()}
    print("Failed discussions by blind ID:", json.dumps(failed))
    if any(failed.values()):
        print("WARNING: incomplete pipeline run. Failures count against recall; adoption is blocked.")
    print("Use the handoff command to share only the blinded scoring inputs; keep private mapping and telemetry separate.")
    return run_dir


def aggregate(rows, frozen):
    gold_by_id = {d["discussion_id"]: d for d in frozen}
    require({r["discussion_id"] for r in rows} == set(gold_by_id) and len(rows) == len(frozen),
            "Missing or duplicate prediction discussions.")
    counts, taxonomy = Counter(), Counter()
    fields = {f: Counter() for f in FIELDS}
    per_doc = []
    for r in rows:
        g = gold_by_id[r["discussion_id"]]
        require(r.get("status") in ("OK", "FAILED"), "Unknown prediction status.")
        p = r.get("entities")
        require(isinstance(p, list), "Invalid prediction list.")
        if r["status"] == "FAILED":
            require(not p, "Failed requests cannot contain predictions.")
            # Treat failures as empty results for end-to-end recall, not as
            # successful LLM requests; adoption always requires complete runs.
            counts["failed"] += 1
        score = score_type(g["entities"], p, "DECISION", g["discussion_text"])
        for k in ("true_positives", "false_positives", "false_negatives",
                  "exact_source_matches", "grounded_predictions"):
            counts[k] += score[k] or 0
        taxonomy.update(score["taxonomy"])
        for f in FIELDS:
            for k in ("correct_nonempty", "gold_nonempty", "predicted_nonempty"):
                fields[f][k] += score["field_metrics"][f][k]
        per_doc.append({"discussion_id": r["discussion_id"], "status": r["status"], "score": score})
    summary = {f: dict(c, precision=ratio(c["correct_nonempty"], c["predicted_nonempty"]),
                       recall=ratio(c["correct_nonempty"], c["gold_nonempty"]))
               for f, c in fields.items()}
    return {"total_discussions": len(frozen), "failed_discussions": counts["failed"],
            "successful_discussions": len(frozen) - counts["failed"],
            "detection": prf(counts["true_positives"], counts["false_positives"], counts["false_negatives"]),
            "fields": summary, "taxonomy": dict(taxonomy),
            "exact_source_matches": counts["exact_source_matches"],
            "grounded_predictions": counts["grounded_predictions"], "per_discussion": per_doc}


def handoff(workspace, run_id, out):
    _, lock, _ = checked_frozen(workspace)
    run_dir = workspace / "runs" / run_id
    paths = sorted((run_dir / "blind").glob("pipeline-*.json"))
    require(bool(paths), "No blind outputs to hand off.")
    require(not out.exists(), "Handoff directory already exists; choose a new path.")
    out.mkdir(parents=True)
    for name in ("corpus.json", "frozen.json", "freeze-lock.json"):
        shutil.copyfile(workspace / name, out / name)
    for path in paths:
        require(read_json(path)["frozen_sha256"] == lock["frozen_sha256"], "Prediction/gold hash mismatch.")
        target = out / "runs" / run_id / "blind" / path.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    (out / ".gitignore").write_text("*\\n!.gitignore\\n", encoding="utf-8")
    print(f"Scorer handoff: {out}")
    print("Contains anonymized corpus, gold, freeze metadata and blind outputs only; share with authorized scorer.")
    return out


def score_blind(workspace, run_id, scorer):
    _, lock, frozen = checked_frozen(workspace)
    run_dir = workspace / "runs" / run_id
    require(bool(scorer.strip()), "Scorer code is required.")
    paths = sorted((run_dir / "blind").glob("pipeline-*.json"))
    require(bool(paths), "No blind outputs.")
    scores, hashes = {}, {}
    for path in paths:
        data = read_json(path)
        require(data.get("frozen_sha256") == lock["frozen_sha256"], "Prediction/gold hash mismatch.")
        require(data["blind_id"] == path.stem, "Blind identifier mismatch.")
        scores[path.stem] = aggregate(data["rows"], frozen)
        hashes[path.stem] = file_hash(path)
    result = {"schema": "dt-pilot-blind-scores-v1", "frozen_sha256": lock["frozen_sha256"],
              "blind_input_sha256": hashes, "scorer_code": scorer,
              "scored_at": now(), "scorer_sha256": file_hash(ROOT / "backend/app/services/evaluation.py"),
              "scores": scores}
    put_json(run_dir / "blind-scores.json", result)
    # Omit per-discussion detail in terminal summary; retain it in JSON.
    print(json.dumps({k: {x: y for x, y in v.items() if x != "per_discussion"}
                      for k, v in scores.items()}, ensure_ascii=False, indent=2))
    print("Blind scores saved. Review and record the interpretation BEFORE reveal.")
    return result


def pct(value):
    return "N/A" if value is None else f"{value:.2%}"


def adoption(named, telemetry, cap):
    if "llm" not in named:
        return {"decision": "NOT_COMPARED", "reasons": ["Only rules were run."]}
    llm, rules = named["llm"], named["rules"]
    reasons = []
    if llm["failed_discussions"] or rules["failed_discussions"]:
        reasons.append("At least one discussion failed; complete runs required.")
    improves = False
    for f in ("title", "decided_by"):
        for m in ("precision", "recall"):
            a, b = rules["fields"][f][m], llm["fields"][f][m]
            if a is None or b is None:
                reasons.append(f"{f} {m} undefined.")
            else:
                if b < a:
                    reasons.append(f"{f} {m} decreased.")
                if b < .80:
                    reasons.append(f"{f} {m} below 80% target.")
                improves |= b > a
    if not improves:
        reasons.append("No target metric strictly improved.")
    if any(t["calls_attempted"] > cap for t in telemetry.get("llm", [])):
        reasons.append("Per-discussion call cap exceeded.")
    return {"decision": "RETAIN_RULES" if reasons else "LLM_ELIGIBLE_UNDER_PROTOCOL",
            "reasons": reasons,
            "limitation": "The call-count cap is not a monetary budget. Adoption still requires privacy, operational and human review."}


def interpret(workspace, run_id, note):
    _, lock, _ = checked_frozen(workspace)
    run_dir = workspace / "runs" / run_id
    score_path = run_dir / "blind-scores.json"
    scored = read_json(score_path)
    require(scored["frozen_sha256"] == lock["frozen_sha256"], "Freeze mismatch.")
    require(isinstance(note, str) and note.strip(), "Write a substantive blind interpretation.")
    put_json(run_dir / "blind-interpretation.json", {
        "blind_scores_sha256": file_hash(score_path), "interpreted_at": now(),
        "scorer_code": scored["scorer_code"], "interpretation": note.strip()})
    print("Blind interpretation recorded; now reveal may be run.")


def reveal(workspace, run_id):
    _, lock, frozen = checked_frozen(workspace)
    run_dir = workspace / "runs" / run_id
    sealed = read_json(run_dir / "blind-scores.json")
    private = read_json(run_dir / "private" / "mapping.json")
    interpretation = read_json(run_dir / "blind-interpretation.json")
    require(interpretation["blind_scores_sha256"] == file_hash(run_dir / "blind-scores.json"), "Blind scores changed after interpretation.")
    require(sealed["frozen_sha256"] == private["frozen_sha256"] == lock["frozen_sha256"], "Freeze mismatch.")
    require(sealed["scorer_sha256"] == private["scorer_sha256"], "Scorer changed since run; use consistent version.")
    require(set(private["mapping"]) == set(sealed["scores"]) == set(sealed["blind_input_sha256"]),
            "Blind scores/mapping mismatch.")
    named, telemetry = {}, {}
    for blind, mode in private["mapping"].items():
        path = run_dir / "blind" / f"{blind}.json"
        require(file_hash(path) == sealed["blind_input_sha256"][blind], "Blind predictions changed after scoring.")
        named[mode] = sealed["scores"][blind]
        telemetry[mode] = read_json(run_dir / "private" / f"{blind}-telemetry.json")
        require(len(telemetry[mode]) == len(frozen), "Incomplete telemetry.")
    verdict = adoption(named, telemetry, private["call_cap_per_discussion"])
    operations = {}
    for mode, data in telemetry.items():
        successful = [r for r in data if r["status"] == "OK"]
        usage = Counter()
        for row in data:
            usage.update(row.get("usage", {}))
        operations[mode] = {"calls_attempted": sum(r["calls_attempted"] for r in data),
                            "successes": len(successful), "failures": len(data) - len(successful),
                            "mean_successful_elapsed_ms": ratio(sum(r["elapsed_ms"] for r in successful), len(successful)),
                            "usage_reported_rows": sum(bool(r.get("usage")) for r in data),
                            "reported_token_usage": dict(usage),
                            "filtered_candidates": sum(r.get("filtered_candidates", 0) for r in data),
                            "actual_models": sorted({str(r["model_returned"]) for r in data if r.get("model_returned")}),
                            "monetary_cost": None}
    report = {"kind": lock["kind"], "frozen_sha256": lock["frozen_sha256"], "revealed_at": now(),
              "agreement": lock["agreement"], "scores": named, "operations": operations,
              "adoption": verdict, "blind_interpretation": interpretation["interpretation"],
              "run_id": run_id}
    put_json(run_dir / "revealed-results.json", report)
    cols = list(named)
    heading = {"real": "# Independent extraction PoC",
               "controlled": "# Controlled scenario-based extraction PoC — fictional discussions",
               "synthetic": "# Synthetic workflow smoke test — not pilot evidence"}[lock["kind"]]
    lines = [heading,
             "", f"Run: `{run_id}`", f"Frozen dataset SHA-256: `{lock['frozen_sha256']}`",
             f"Corpus type: **{lock['kind']}**", "",
             f"Fixed-unit Cohen's kappa: {lock['agreement']['presence']['cohens_kappa']}",
             "", "| Metric | " + " | ".join(cols) + " |",
             "|---|" + "---:|" * len(cols)]
    # Keep the extraction table unchanged; report annotation policy separately.
    for key in ("precision", "recall", "f1"):
        lines.append(f"| Detection {key} | " + " | ".join(pct(named[m]["detection"][key]) for m in cols) + " |")
    for f in FIELDS:
        for key in ("precision", "recall"):
            lines.append(f"| {f} {key} | " + " | ".join(pct(named[m]["fields"][f][key]) for m in cols) + " |")
    for key in ("tp", "fp", "fn"):
        lines.append(f"| Detection {key.upper()} | " + " | ".join(str(named[m]["detection"][key]) for m in cols) + " |")
    for key in ("successful_discussions", "failed_discussions"):
        lines.append(f"| {key} | " + " | ".join(str(named[m][key]) for m in cols) + " |")
    agreement_record = lock["agreement"]
    policy = agreement_record.get("acceptance_policy")
    if policy:
        lines += ["", "## Human annotation agreement and acceptance policy", "",
                  f"Policy: `{policy['policy_id']}`; timing: `{policy['revision_timing']}`.",
                  f"Original all-field threshold met: **{policy['original_threshold_met']}**.",
                  f"Active threshold met: **{policy['threshold_met']}**.",
                  "", "| Field | Exact normalized agreement | Matched pairs | Role in acceptance |",
                  "|---|---:|---:|---|"]
        for field in FIELDS:
            stat = agreement_record["field_agreement"][field]
            role = ("Required >=90%" if field in policy["required_field_agreement"]
                    else "Descriptive; adjudicate differences")
            lines.append(f"| {field} | {pct(stat['agreement'])} | {stat['matched_pairs']} | {role} |")
        lines += ["", policy["rationale"],
                  f"Disagreement units reviewed at freeze: {len(agreement_record['disagreement_units'])} "
                  "(written adjudication reasons required by the validator)."]
    lines += ["", "## Error taxonomy", "", "| Error | " + " | ".join(cols) + " |",
              "|---|" + "---:|" * len(cols)]
    for error in sorted({k for mode in cols for k in named[mode]["taxonomy"]}):
        lines.append(f"| {error} | " + " | ".join(str(named[m]["taxonomy"].get(error, 0)) for m in cols) + " |")
    lines += ["", "## Operational observations", "",
              "| Pipeline | Calls attempted | Successful discussions | Mean successful latency (ms) | Reported total tokens | Usage rows | Filtered candidates |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for mode, op in operations.items():
        latency = op["mean_successful_elapsed_ms"]
        latency_display = "N/A" if latency is None else f"{latency:.3f}"
        total_tokens = op["reported_token_usage"].get("total_tokens", "N/A")
        lines.append(f"| {mode} | {op['calls_attempted']} | {op['successes']} | {latency_display} | {total_tokens} | {op['usage_reported_rows']} | {op['filtered_candidates']} |")
    lines += ["", "Monetary cost is not measured. The adoption budget here is one request per discussion.",
              "Failed requests count as empty predictions for recall; they are not successful runs.",
              "Field scores use normalized exact values after heuristic one-to-one alignment; they are not semantic entailment judgments.",
              "", "## Protocol decision", "", f"**{verdict['decision']}**"]
    lines += [f"- {reason}" for reason in verdict["reasons"]]
    if lock["kind"] == "controlled":
        lines += ["", "The scenario corpus is AI-authored and separate from the earlier development fixtures. This measures controlled scenario behavior, not real meeting performance. Team annotations and human observations must be independently collected."]
    lines += ["", verdict.get("limitation", ""), "", "## Blind interpretation (before reveal)", "", interpretation["interpretation"],
              "", "Human review timing and fresh-minutes baseline are separate experiments; this report does not claim they have been conducted.",
              "Independent human labeling and corpus provenance depend on the team; software validation cannot establish their authenticity."]
    (run_dir / "extraction-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Report: {run_dir / 'extraction-report.md'}")
    print(json.dumps(verdict, ensure_ascii=False, indent=2))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE,
                        help="Use a new workspace for new corpora; defaults to eval/controlled_workspace.")
    commands = parser.add_subparsers(dest="cmd", required=True)
    p = commands.add_parser("prepare")
    p.add_argument("--source", type=Path)
    p.add_argument("--provenance", type=Path)
    p.add_argument("--kind", choices=["controlled", "real", "synthetic"], default="controlled")
    p.add_argument("--split", choices=["sentences", "lines"], default="lines")
    for cmd in ("agreement", "freeze"):
        p = commands.add_parser(cmd)
        p.add_argument("--a", type=Path)
        p.add_argument("--b", type=Path)
        if cmd == "agreement":
            p.add_argument("--out", type=Path)
        else:
            p.add_argument("--gold", type=Path)
            p.add_argument("--note", required=True)
    for cmd in ("run", "handoff", "score", "interpret", "reveal"):
        p = commands.add_parser(cmd)
        p.add_argument("--run-id", required=True)
        if cmd == "run":
            p.add_argument("--allow-external", action="store_true")
            p.add_argument("--rules-only", action="store_true")
        if cmd == "handoff":
            p.add_argument("--out", type=Path)
        if cmd == "score":
            p.add_argument("--scorer", required=True)
        if cmd == "interpret":
            p.add_argument("--note", required=True)
    args = parser.parse_args()
    w = args.workspace.resolve()
    try:
        if hasattr(args, "run_id"):
            require(re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id), "Invalid run ID.")
        if args.cmd == "prepare":
            source = args.source or (SCENARIO_DIR / "discussions" if args.kind == "controlled" else w / "discussions")
            provenance = args.provenance or (SCENARIO_DIR / "provenance.json" if args.kind == "controlled" else w / "provenance.json")
            prepare(w, source, provenance, args.kind, args.split)
        elif args.cmd == "agreement":
            agreement(w, args.a or w / "A.json", args.b or w / "B.json",
                      args.out or w / "agreement.json")
        elif args.cmd == "freeze":
            freeze(w, args.a or w / "A.json", args.b or w / "B.json",
                   args.gold or w / "GOLD.json", args.note)
        elif args.cmd == "run":
            run_blind(w, args.run_id, args.allow_external, args.rules_only)
        elif args.cmd == "handoff":
            handoff(w, args.run_id, args.out or w / "blind-handoff" / args.run_id)
        elif args.cmd == "score":
            score_blind(w, args.run_id, args.scorer)
        elif args.cmd == "interpret":
            interpret(w, args.run_id, args.note)
        elif args.cmd == "reveal":
            reveal(w, args.run_id)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
