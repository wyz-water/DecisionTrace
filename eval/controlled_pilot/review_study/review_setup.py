"""Set up four isolated local review-study projects and capture real outputs.

Run from the project root. Writes only new projects/discussions/candidates and a
new evidence folder. Never confirms/rejects, edits decisions, resets the DB,
sends data to an external service, or simulates a participant.
"""
import argparse
import csv
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pilot import DEFAULT_WORKSPACE, checked_frozen, read_json, put_json, require, now
from gate_counts import summarize
from app.services.extractor import rule_based_extract

API = "http://127.0.0.1:8000"
IDS = [f"D{i:02}" for i in range(1, 17)]
EXPECTED_HASH = "c412f9c3597f950f7e33ed05df0204151816ccf03b44446d5af867dcd6e6756d"
PLAN = [("P01", "manual", 1), ("P01", "review", 2),
        ("P02", "review", 1), ("P02", "manual", 2)]
CSV_FIELDS = ["participant_code", "itemset_id", "condition", "order", "elapsed_seconds",
              "tp", "fp", "fn", "candidates_reviewed", "confirmed", "rejected",
              "confirmed_with_original", "edited", "notes"]


def request(method, path, body=None):
    content = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = Request(API + path, data=content, method=method, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def list_pages(path, project_id):
    result = []
    seen = set()
    while True:
        page = request("GET", path + "?" + urlencode(
            {"project_id": project_id, "limit": 100, "offset": len(result)}))
        for row in page["items"]:
            require(row["project_id"] == project_id and row["id"] not in seen,
                    "Scope or pagination changed; stop editing and retry.")
            seen.add(row["id"])
            result.append(row)
        if not page["has_more"]:
            require(len(result) == page["total"], "Incomplete page snapshot.")
            return result
        require(page["items"], "Empty intermediate page.")


def source_material(workspace):
    corpus, lock, frozen = checked_frozen(workspace)
    require(lock["frozen_sha256"] == EXPECTED_HASH, "This kit is specific to the team's R01 frozen reference.")
    by_id = {x["discussion_id"]: x for x in corpus["discussions"]}
    gold = {x["discussion_id"]: x for x in frozen}
    selected = [by_id[k] for k in IDS]
    require(all(gold[x["discussion_id"]]["discussion_text"] == x["discussion_text"]
                for x in selected), "Reference text mismatch.")
    require(sum(len(gold[k]["entities"]) for k in IDS) == 19, "Expected 19 reference decisions.")
    counts = {x["discussion_id"]: len(rule_based_extract(x["discussion_text"])) for x in selected}
    require(sum(counts.values()) == 10, "Local rules no longer match the ten-candidate selection.")
    return selected, gold, counts


def session_dir(workspace, session):
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,32}", session) is not None, "Invalid session name.")
    return workspace / "review-study" / session


def prepare(workspace, session):
    selected, gold, counts = source_material(workspace)
    folder = session_dir(workspace, session)
    require(not folder.exists(), "Session exists; do not reuse a partially or fully prepared session.")
    require(request("GET", "/health").get("status") == "healthy", "Backend not healthy.")
    existing = {p["name"] for p in request("GET", "/projects")}
    names = [f"Study-{session}-{p}-{c}" for p, c, _ in PLAN]
    require(not existing.intersection(names), "Study project name already exists; choose a new session.")
    folder.mkdir(parents=True)
    record = {"session": session, "status": "PREPARING", "prepared_at": now(),
              "reference_sha256": EXPECTED_HASH, "itemset_id": "S01-D01-D16",
              "reference_decisions": 19, "planned_candidates": 10,
              "projects": []}
    path = folder / "setup.json"
    put_json(path, record)
    # Write the plan incrementally, so partial creations remain traceable.
    for (participant, condition, order), name in zip(PLAN, names):
        project = request("POST", "/projects", {"name": name, "description":
            "Dedicated controlled review study; do not reset or reuse."})
        entry = {"participant_code": participant, "condition": condition, "order": order,
                 "project_id": project["id"], "project_name": name, "discussion_map": {}}
        record["projects"].append(entry)
        put_json(path, record, True)
        for doc in selected:
            did = doc["discussion_id"]
            discussion = request("POST", "/discussions", {
                "project_id": project["id"], "title": did, "content": doc["discussion_text"]})
            entry["discussion_map"][did] = discussion["id"]
            put_json(path, record, True)
            if condition == "review":
                result = request("POST", f"/candidates/extract/{discussion['id']}")
                require(result["created"] == counts[did] and result["skipped"] == 0,
                        f"{name}/{did}: candidate count differs; verify backend rules mode.")
                require(all(c.get("extraction_method") == "rules" for c in result["candidates"]),
                        "Backend was not in rules mode. Stop; restart backend explicitly in rules mode.")
        candidates = list_pages("/candidates", project["id"])
        require(len(candidates) == (10 if condition == "review" else 0) and
                all(c["status"] == "PENDING" for c in candidates),
                "Unexpected initial queue.")
        require(request("GET", f"/decisions?project_id={project['id']}") == [],
                "Study project is not empty.")
        entry["initial_candidates"] = len(candidates)
        put_json(path, record, True)
        print(f"{name}: project #{project['id']}, 16 discussions, {len(candidates)} candidates")
    # Organizer-only reference; never show it during participant timing.
    with (folder / "organizer-reference.csv").open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["reference_id", "discussion_id", "title", "rationale", "decided_by", "span"])
        for did in IDS:
            for i, entity in enumerate(gold[did]["entities"], 1):
                fields = entity["fields"]
                writer.writerow([f"{did}-R{i}", did, fields["title"], fields["rationale"],
                                 fields["decided_by"], entity["span"]])
    with (folder / "review-observations.csv").open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for participant, condition, order in PLAN:
            writer.writerow({"participant_code": participant, "itemset_id": record["itemset_id"],
                             "condition": condition, "order": order})
    record["status"] = "READY"
    put_json(path, record, True)
    print(f"Ready: {folder}. Do not share organizer-reference.csv before timing.")


def capture(workspace, session, participant, condition, seconds):
    require(math.isfinite(seconds) and seconds > 0, "Enter actual positive measured seconds.")
    folder = session_dir(workspace, session)
    plan = read_json(folder / "setup.json")
    require(plan["status"] == "READY", "Setup not complete.")
    entry = next(x for x in plan["projects"] if x["participant_code"] == participant
                 and x["condition"] == condition)
    project_id = entry["project_id"]
    filename = folder / f"{participant}-{condition}-snapshot.json"
    require(not filename.exists(), "Snapshot already exists; retain it and record corrections separately.")
    discussions = list_pages("/discussions", project_id)
    selected, _, _ = source_material(workspace)
    expected = {entry["discussion_map"][x["discussion_id"]]:
                (x["discussion_id"], x["discussion_text"]) for x in selected}
    require(len(discussions) == 16 and all(d["id"] in expected and
                (d["title"], d["content"]) == expected[d["id"]] for d in discussions),
                "Study discussion text or scope changed.")
    candidates = list_pages("/candidates", project_id)
    counts = summarize(candidates)
    if condition == "review":
        require(counts["total_candidates"] == counts["candidates_reviewed"] == 10 and
                counts["pending_or_other"] == 0, "Review must finish exactly ten candidates.")
        require(all(c.get("extraction_method") == "rules" for c in candidates), "Unexpected extraction mode.")
    else:
        require(not candidates, "Manual project contains candidates; this is not a manual-only condition.")
    decisions = request("GET", f"/decisions?project_id={project_id}")
    require(all(d["project_id"] == project_id for d in decisions), "Decision scope mismatch.")
    put_json(filename, {"captured_at": now(), "participant_code": participant, "condition": condition,
        "order": entry["order"], "project_id": project_id, "elapsed_seconds": seconds,
        "discussion_map": entry["discussion_map"], "decisions": decisions,
        "gate_counts": counts, "candidates": candidates})
    print(f"Captured {len(decisions)} final records: {filename}")
    print(json.dumps(counts, ensure_ascii=False, indent=2))
    print("Organizer: score decisions one-to-one against the reference, then fill observation CSV.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
    subs = ap.add_subparsers(dest="cmd", required=True)
    p = subs.add_parser("prepare")
    p.add_argument("--session", default="REVIEW01")
    p.add_argument("--rules-backend-confirmed", action="store_true")
    c = subs.add_parser("capture")
    c.add_argument("--session", default="REVIEW01")
    c.add_argument("--participant", choices=["P01", "P02"], required=True)
    c.add_argument("--condition", choices=["manual", "review"], required=True)
    c.add_argument("--seconds", type=float, required=True)
    args = ap.parse_args()
    try:
        if args.cmd == "prepare":
            require(args.rules_backend_confirmed,
                    "Start backend with DECISIONTRACE_EXTRACTION_MODE=rules, then acknowledge the setting.")
            prepare(args.workspace, args.session)
        else:
            capture(args.workspace, args.session, args.participant, args.condition, args.seconds)
    except (ValueError, OSError, KeyError, TypeError, StopIteration) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print("No existing project was deleted. Keep any partial setup.json; use a new session if needed.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
