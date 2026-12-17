"""Aggregate actual paired review and minutes-baseline observations.

Run after the team records real observations in the supplied CSV templates.
Does not simulate participants, read the production database, or send data.
"""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import median
import sys
from pilot import DEFAULT_WORKSPACE, require, ratio, prf, put_json, pct, now, file_hash


def rows(path, fields):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        require(set(fields) <= set(reader.fieldnames or []),
                f"{path.name}: missing required columns")
        data = [row for row in reader if any((v or "").strip() for v in row.values() if isinstance(v, str))]
    require(data, f"{path.name}: no observations. Do not fill fabricated values.")
    return data


def text(row, key):
    val = (row.get(key) or "").strip()
    require(val, f"Missing {key}")
    return val


def integer(row, key):
    val = int(text(row, key))
    require(val >= 0, f"{key} cannot be negative")
    return val


def duration(row):
    val = float(text(row, "elapsed_seconds"))
    require(math.isfinite(val) and val > 0, "elapsed_seconds must be finite and positive")
    return val


def quality(row):
    tp, fp, fn = (integer(row, k) for k in ("tp", "fp", "fn"))
    return {"tp": tp, "fp": fp, "fn": fn}


def pooled_quality(records):
    return prf(*(sum(row[k] for row in records) for k in ("tp", "fp", "fn")))


def review_report(path):
    data = rows(path, ("participant_code", "itemset_id", "condition", "order", "elapsed_seconds",
                       "tp", "fp", "fn", "candidates_reviewed", "confirmed", "rejected",
                       "confirmed_with_original", "edited", "notes"))
    pairs = defaultdict(dict)
    for row in data:
        participant, itemset = text(row, "participant_code"), text(row, "itemset_id")
        condition = text(row, "condition").lower()
        require(condition in ("manual", "review"), "condition must be manual or review")
        key = (participant, itemset)
        require(condition not in pairs[key], "Duplicate participant/itemset/condition")
        order = integer(row, "order")
        require(order in (1, 2), "order must be 1 or 2")
        item = dict(quality(row), order=order, seconds=duration(row))
        if condition == "review":
            n, c, r, comparable, e = (integer(row, k) for k in
                                      ("candidates_reviewed", "confirmed", "rejected", "confirmed_with_original", "edited"))
            require(n == 10 and c+r == n, "Review must cover exactly 10 candidates, all confirmed or rejected.")
            require(e <= comparable <= c, "Edited count must be <= confirmed with originals <= confirmed.")
            item.update(candidates=n, confirmed=c, rejected=r, comparable=comparable, edited=e)
        else:
            require(all(not (row.get(k) or "").strip() or (row[k] or "").strip() == "0"
                        for k in ("candidates_reviewed", "confirmed", "rejected", "confirmed_with_original", "edited")),
                    "Manual condition must leave gate-count fields blank or zero.")
        pairs[key][condition] = item
    individual = []
    manual, review = [], []
    for (participant, itemset), pair in sorted(pairs.items()):
        require(set(pair) == {"manual", "review"}, f"Incomplete paired conditions for {participant}/{itemset}")
        a,b = pair["manual"],pair["review"]
        require(a["order"] != b["order"], f"Both conditions have the same order: {participant}/{itemset}")
        require(a["tp"]+a["fn"] == b["tp"]+b["fn"] > 0, "Both conditions must use the same nonempty gold reference.")
        individual.append({"participant_code": participant, "itemset_id": itemset,
                           "first_condition": "manual" if a["order"]==1 else "review",
                           "manual_seconds":a["seconds"], "review_seconds":b["seconds"],
                           "time_saved": 1-b["seconds"]/a["seconds"]})
        manual.append(a); review.append(b)
    mtime, rtime = sum(x["seconds"] for x in manual), sum(x["seconds"] for x in review)
    first_manual = sum(x["first_condition"]=="manual" for x in individual)
    confirmed = sum(r["confirmed"] for r in review)
    rejected = sum(r["rejected"] for r in review)
    comparable = sum(r["comparable"] for r in review)
    edited = sum(r["edited"] for r in review)
    save = 1-rtime/mtime
    return {"source_sha256":file_hash(path), "pairs":len(individual),
            "participants":len({p["participant_code"] for p in individual}),
            "manual_first":first_manual, "review_first":len(individual)-first_manual,
            "manual_total_seconds":mtime, "review_total_seconds":rtime,
            "pooled_time_saved":save, "median_individual_time_saved":median(x["time_saved"] for x in individual),
            "time_target_met":save>=.5,
            "manual_quality":pooled_quality(manual), "review_quality":pooled_quality(review),
            "gate":{"reviewed":confirmed+rejected, "confirmed":confirmed, "rejected":rejected,
                    "confirmation_rate":ratio(confirmed, confirmed+rejected),
                    "rejection_rate":ratio(rejected, confirmed+rejected),
                    "confirmed_with_original":comparable, "edited":edited,
                    "edit_rate":ratio(edited, comparable)},
            "individual":individual}


def minutes_report(path):
    data = rows(path, ("trial_id", "group_code", "condition", "elapsed_seconds", "tp", "fp", "fn",
                       "fresh_discussion_confirmed", "notes"))
    pairs = defaultdict(dict)
    for row in data:
        trial, group = text(row,"trial_id"),text(row,"group_code")
        condition=text(row,"condition").lower()
        require(condition in ("minutes","decisiontrace"), "condition must be minutes or decisiontrace")
        require(text(row,"fresh_discussion_confirmed").lower() in ("yes","true","1"),
                "Confirm each discussion is fresh and outside the extraction gold corpus.")
        require(condition not in pairs[trial], f"Duplicate condition for {trial}")
        pairs[trial][condition]=dict(quality(row),group=group,seconds=duration(row))
    trials=[]; manual=[]; system=[]
    for trial, pair in sorted(pairs.items()):
        require(set(pair)=={"minutes","decisiontrace"},f"Incomplete conditions for {trial}")
        a,b=pair["minutes"],pair["decisiontrace"]
        require(a["group"]!=b["group"],f"Use distinct groups for {trial}")
        require(a["tp"]+a["fn"]==b["tp"]+b["fn"]>0,"Both conditions need the same nonempty gold reference.")
        trials.append({"trial_id":trial,"minutes_seconds":a["seconds"],"decisiontrace_seconds":b["seconds"],
                       "complete_and_correct":b["fn"]==0 and b["fp"]==0,
                       "no_slower":b["seconds"]<=a["seconds"],
                       "premise_met":b["fn"]==0 and b["fp"]==0 and b["seconds"]<=a["seconds"]})
        manual.append(a);system.append(b)
    at,bt=sum(x["seconds"] for x in manual),sum(x["seconds"] for x in system)
    return {"source_sha256":file_hash(path),"trials":len(trials),
            "minutes_total_seconds":at,"decisiontrace_total_seconds":bt,
            "pooled_time_saved":1-bt/at,"minutes_quality":pooled_quality(manual),
            "decisiontrace_quality":pooled_quality(system),
            "all_trials_premise_met":all(t["premise_met"] for t in trials),"individual":trials}


def generate(review_csv, minutes_csv, out):
    require(review_csv is not None or minutes_csv is not None, "Provide at least one completed CSV.")
    report={"generated_at":now(),"review":review_report(review_csv) if review_csv else None,
            "minutes_baseline":minutes_report(minutes_csv) if minutes_csv else None}
    out.mkdir(parents=True,exist_ok=True)
    json_path=out/"human-study-results.json"
    md_path=out/"human-study-report.md"
    require(not json_path.exists() and not md_path.exists(), "Report already exists; choose a new output folder.")
    lines=["# Human verification and minutes baseline", "",
           "Results calculated from team-supplied CSV observations. This tool does not verify participant identity, recording authenticity, consent or experimental independence.", ""]
    r=report["review"]
    if r:
        lines += ["## Review versus manual entry", "",
                  f"Paired observations: {r['pairs']}; distinct participant codes: {r['participants']}.",
                  f"Condition order: manual first {r['manual_first']}; review first {r['review_first']}.",
                  f"Total manual time: {r['manual_total_seconds']:.2f} s; review time: {r['review_total_seconds']:.2f} s.",
                  f"Pooled paired time saving: **{pct(r['pooled_time_saved'])}**; median paired saving: {pct(r['median_individual_time_saved'])}.",
                  f"50% time-saving target: {'met' if r['time_target_met'] else 'not met'}.",
                  "", "| Condition | Precision | Recall | F1 |", "|---|---:|---:|---:|"]
        for name,key in (("Manual","manual_quality"),("Review","review_quality")):
            q=r[key];lines.append(f"| {name} | {pct(q['precision'])} | {pct(q['recall'])} | {pct(q['f1'])} |")
        g=r["gate"];lines += ["",f"Confirmed {g['confirmed']}/{g['reviewed']} ({pct(g['confirmation_rate'])}); rejected {g['rejected']}/{g['reviewed']} ({pct(g['rejection_rate'])}).",
                                f"Edited {g['edited']}/{g['confirmed_with_original']} comparable confirmed records ({pct(g['edit_rate'])}).",
                                "The edit denominator excludes confirmed records without original payloads.",
                                "Interpret time and output quality together. Order and learning effects, sample size and repeated participants limit generalization.",""]
    else:
        lines += ["## Review versus manual entry", "", "Not measured in this report.", ""]
    m=report["minutes_baseline"]
    if m:
        lines += ["## Fresh discussion versus traditional minutes", "",
                  f"Paired trials: {m['trials']}.",
                  f"Total minutes-workflow time: {m['minutes_total_seconds']:.2f} s; DecisionTrace time: {m['decisiontrace_total_seconds']:.2f} s.",
                  f"Pooled time saving: {pct(m['pooled_time_saved'])}.",
                  "", "| Condition | Precision | Recall | F1 |", "|---|---:|---:|---:|"]
        for name,key in (("Minutes","minutes_quality"),("DecisionTrace","decisiontrace_quality")):
            q=m[key];lines.append(f"| {name} | {pct(q['precision'])} | {pct(q['recall'])} | {pct(q['f1'])} |")
        lines += ["", f"All trials meet the operational premise (no slower, no missed or extra decisions): {'yes' if m['all_trials_premise_met'] else 'no'}.",
                  "Compare the same fresh transcript and gold reference; this is not a population-level causal estimate.",""]
    else:
        lines += ["## Fresh discussion versus traditional minutes", "", "Not measured in this report.", ""]
    put_json(json_path, report)
    md_path.write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(f"Human-study report: {md_path}")
    return report


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--review",type=Path)
    ap.add_argument("--minutes",type=Path)
    ap.add_argument("--out",type=Path,default=DEFAULT_WORKSPACE/"human-results")
    args=ap.parse_args()
    try:
        generate(args.review,args.minutes,args.out)
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(f"ERROR: {exc}",file=sys.stderr)
        raise SystemExit(2)
