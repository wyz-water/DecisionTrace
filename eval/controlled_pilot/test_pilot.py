"""Self-tests for the new PoC workflow; all inputs synthetic, all model calls mocked."""
import contextlib
import copy
import csv
import io
import json
import os
from pathlib import Path
import tempfile
import shutil
import unittest
from unittest.mock import patch
from pilot import (prepare, validate_annotation, load_pair, agree, freeze, checked_frozen,
                   run_blind, handoff, score_blind, interpret, reveal, put_json, read_json,
                   aggregate, adoption, api_call, SCENARIO_DIR, agreement_policy)
from human_study import review_report, minutes_report, generate
from gate_counts import summarize


def synthetic_workspace(path):
    src=path/"discussions";src.mkdir(parents=True)
    (src/"s1.txt").write_text("Alice decided to use Redis because it is fast.\nNo further action.",encoding="utf-8")
    (src/"s2.txt").write_text("我们决定采用 SQLite，因为部署简单。\n会议继续讨论。",encoding="utf-8")
    provenance=path/"provenance.json"
    put_json(provenance,{"source_description":"Synthetic software test only","collection_period":"Not a real pilot",
        "selection_method":"Constructed examples","anonymization":"No real participants","permission_confirmed":False,
        "anonymized":False,"external_model_processing_approved":False})
    corpus=prepare(path,src,provenance,"synthetic","lines")
    entries={}
    for doc in corpus["discussions"]:
        for i,u in enumerate(doc["units"]):
            positive=i==0
            if positive:
                fields=({"title":"Redis","rationale":"it is fast","decided_by":"Alice"} if doc["discussion_id"]=="D01"
                        else {"title":"SQLite","rationale":"部署简单","decided_by":None})
                entities=[{"type":"DECISION","fields":fields,"span":u["text"].rstrip("。.")}]
            else: entities=[]
            entries[u["unit_id"]]={"label":int(positive),"entities":entities,"note":""}
    for role in ("A","B","GOLD"):
        put_json(path/f"{role}.json",{"schema":"dt-pilot-annotation-v1","corpus_sha256":corpus["corpus_sha256"],
            "role":role,"annotator_code":"TEST_"+role,"entries":entries})
    return corpus


class ControlledPolicyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.w = Path(self.temp.name) / "controlled"
        source = self.w / "discussions"
        source.mkdir(parents=True)
        for i in range(20):
            # Test-only constructed corpus, unrelated to the team's evaluation set.
            first = (f"Tester chose option {i}." if i < 10 else f"测试员决定使用方案{i}。")
            (source / f"test{i:02}.txt").write_text(
                first + "\nStatus only.\nNo decision.\nOpen issue.\nStill open.",
                encoding="utf-8")
        provenance = self.w / "provenance.json"
        put_json(provenance, {"source_description": "Temporary unit-test fixtures",
                             "collection_period": "Not a pilot", "selection_method": "Test only",
                             "anonymization": "Fictional", "controlled_scenario": True})
        self.c = prepare(self.w, source, provenance, "controlled", "lines")
        self.a, self.b, self.g = (self.w / f"{r}.json" for r in ("A", "B", "GOLD"))
        for role, path in zip(("A", "B", "GOLD"), (self.a, self.b, self.g)):
            entries = {}
            for doc in self.c["discussions"]:
                for i, unit in enumerate(doc["units"]):
                    positive = i == 0
                    fields = {"title": "Option" if role != "B" else "Selected option",
                              "rationale": None if role != "B" else "Example wording",
                              "decided_by": "Tester"}
                    entities = ([{"type": "DECISION", "fields": fields, "span": unit["text"]}]
                                if positive else [])
                    entries[unit["unit_id"]] = {"label": int(positive), "entities": entities,
                                                 "note": ("Test adjudication reason" if positive and role == "GOLD" else "")}
            put_json(path, {"schema": "dt-pilot-annotation-v1", "role": role,
                            "corpus_sha256": self.c["corpus_sha256"],
                            "annotator_code": f"TEST_{role}", "entries": entries})

    def test_controlled_title_rationale_descriptive(self):
        c, a, b = load_pair(self.w, self.a, self.b)
        r = agree(c, a, b)
        self.assertEqual(r["field_agreement"]["title"]["agreement"], 0)
        self.assertEqual(r["field_agreement"]["rationale"]["agreement"], 0)
        self.assertEqual(r["field_agreement"]["decided_by"]["agreement"], 1)
        self.assertFalse(r["original_threshold_met"])
        self.assertTrue(r["threshold_met"])
        self.assertEqual(r["acceptance_policy"]["policy_id"], "controlled-adjudication-v2")
        self.assertEqual(len(r["disagreement_units"]), 20)

    def test_controlled_freeze_requires_notes(self):
        gold = read_json(self.g)
        gold["entries"]["D01-U01"]["note"] = ""
        put_json(self.g, gold, True)
        with self.assertRaisesRegex(ValueError, "written adjudication reason"):
            freeze(self.w, self.a, self.b, self.g, "Test note")
        self.assertFalse((self.w / "freeze-lock.json").exists())

    def test_controlled_freeze_records_both_policies(self):
        lock = freeze(self.w, self.a, self.b, self.g, "Test post-hoc rule")
        self.assertFalse(lock["agreement"]["original_threshold_met"])
        self.assertTrue(lock["agreement"]["threshold_met"])
        self.assertEqual(lock["agreement"]["acceptance_policy"]["revision_timing"],
                         "post_hoc_after_first_annotation_round")
        _, checked, _ = checked_frozen(self.w)
        self.assertEqual(lock, checked)
        self.assertEqual(read_json(self.w / "frozen-annotations" / "A.json"), read_json(self.a))
        self.assertEqual(read_json(self.w / "frozen-annotations" / "B.json"), read_json(self.b))

    def test_controlled_low_maker_blocks_freeze(self):
        b = read_json(self.b)
        for doc in self.c["discussions"][:3]:
            b["entries"][doc["units"][0]["unit_id"]]["entities"][0]["fields"]["decided_by"] = "Other"
        put_json(self.b, b, True)
        with self.assertRaisesRegex(ValueError, "threshold not met"):
            freeze(self.w, self.a, self.b, self.g, "Test note")

    def test_controlled_low_kappa_blocks_freeze(self):
        b = read_json(self.b)
        for doc in self.c["discussions"][:12]:
            b["entries"][doc["units"][0]["unit_id"]] = {"label": 0, "entities": [], "note": ""}
        put_json(self.b, b, True)
        with self.assertRaisesRegex(ValueError, "threshold not met"):
            freeze(self.w, self.a, self.b, self.g, "Test note")

    def test_original_policy_and_undefined_values(self):
        fields = {f: {"agreement": v} for f, v in
                  (("title", .33), ("rationale", .77), ("decided_by", .93))}
        presence = {"cohens_kappa": .6094}
        for kind in ("real", "synthetic"):
            self.assertFalse(agreement_policy(kind, presence, fields)["threshold_met"])
        self.assertTrue(agreement_policy("controlled", presence, fields)["threshold_met"])
        self.assertFalse(agreement_policy("controlled", {"cohens_kappa": None}, fields)["threshold_met"])
        fields["decided_by"]["agreement"] = None
        self.assertFalse(agreement_policy("controlled", presence, fields)["threshold_met"])


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.w=Path(self.temp.name)/"workspace"
        self.c=synthetic_workspace(self.w)
        self.a=self.w/"A.json";self.b=self.w/"B.json";self.g=self.w/"GOLD.json"

    def freeze(self):
        return freeze(self.w,self.a,self.b,self.g,"Synthetic test adjudication")

    def test_controlled_set_prepare_without_predictions(self):
        target=self.w/"controlled"
        c=prepare(target, SCENARIO_DIR/"discussions", SCENARIO_DIR/"provenance.json", "controlled", "lines")
        self.assertEqual(c["kind"], "controlled")
        self.assertEqual(len(c["discussions"]),20)
        self.assertEqual(sum(len(d["units"]) for d in c["discussions"]),120)
        self.assertFalse((target/"frozen.json").exists())
        self.assertFalse((target/"runs").exists())
        self.assertFalse((target/"A.json").exists())

    def test_prepare_real_rejects_unapproved_provenance(self):
        with self.assertRaisesRegex(ValueError,"permission"):
            prepare(self.w/"other",self.w/"discussions",self.w/"provenance.json","real","lines")

    def test_agreement_both_negatives_and_fields(self):
        c,a,b=load_pair(self.w,self.a,self.b)
        result=agree(c,a,b)
        self.assertEqual(result["presence"]["neither"],2)
        self.assertEqual(result["presence"]["cohens_kappa"],1)
        self.assertTrue(result["threshold_met"])

    def test_missing_negative_label_rejected(self):
        a=read_json(self.a);del a["entries"]["D01-U02"]
        with self.assertRaisesRegex(ValueError,"every fixed unit"):
            validate_annotation(self.c,a,"A")

    def test_invalid_span_rejected(self):
        a=read_json(self.a);a["entries"]["D01-U01"]["entities"][0]["span"]="invented"
        with self.assertRaisesRegex(ValueError,"substring"):
            validate_annotation(self.c,a,"A")

    def test_duplicate_annotator_rejected(self):
        b=read_json(self.b);b["annotator_code"]="TEST_A";put_json(self.b,b,True)
        with self.assertRaisesRegex(ValueError,"distinct"):
            load_pair(self.w,self.a,self.b)

    def test_low_agreement_blocks_freeze(self):
        b=read_json(self.b);b["entries"]["D01-U01"]={"label":0,"entities":[],"note":""}
        put_json(self.b,b,True)
        with self.assertRaisesRegex(ValueError,"threshold not met"):
            self.freeze()

    def test_freeze_hash_detects_edit(self):
        self.freeze()
        with (self.w/"frozen.json").open("a",encoding="utf-8") as f:f.write(" ")
        with self.assertRaisesRegex(ValueError,"changed"):
            checked_frozen(self.w)

    def test_rules_only_workflow(self):
        self.freeze();r=run_blind(self.w,"rules-only",rules_only=True)
        blind=read_json(r/"blind"/"pipeline-X.json")
        self.assertNotIn("pipeline",blind)
        self.assertNotIn("elapsed_ms",blind["rows"][0])
        score_blind(self.w,"rules-only","TEST_SCORER")
        with self.assertRaises(FileNotFoundError):reveal(self.w,"rules-only")
        interpret(self.w,"rules-only","Synthetic software test interpretation")
        result=reveal(self.w,"rules-only")
        self.assertEqual(result["kind"],"synthetic")
        self.assertEqual(result["adoption"]["decision"],"NOT_COMPARED")
        self.assertTrue((r/"extraction-report.md").exists())

    def test_separate_scorer_handoff(self):
        self.freeze()
        original = run_blind(self.w,"blind",rules_only=True)
        scorer_workspace = handoff(self.w,"blind",self.w/"scorer-copy")
        self.assertFalse((scorer_workspace/"runs"/"blind"/"private").exists())
        score_blind(scorer_workspace,"blind","TEST_SCORER")
        interpret(scorer_workspace,"blind","Synthetic separate scorer test")
        for name in ("blind-scores.json","blind-interpretation.json"):
            shutil.copyfile(scorer_workspace/"runs"/"blind"/name,original/name)
        result = reveal(self.w,"blind")
        self.assertEqual(result["adoption"]["decision"],"NOT_COMPARED")

    def test_model_requires_permission_flag(self):
        self.freeze()
        with self.assertRaisesRegex(ValueError,"allow-external"):
            run_blind(self.w,"blocked")
        self.assertFalse((self.w/"runs"/"blocked").exists())

    def test_failed_model_no_fallback(self):
        self.freeze();calls=[]
        def failed(text,key):
            calls.append(text);raise TimeoutError("mock timeout")
        with patch.dict(os.environ,{"DEEPSEEK_API_KEY":"MOCK_NOT_REAL"}):
            run_blind(self.w,"mock-failed",True,False,failed)
        self.assertEqual(len(calls),2)
        score_blind(self.w,"mock-failed","TEST_SCORER")
        interpret(self.w,"mock-failed","Synthetic failure-path test")
        r=reveal(self.w,"mock-failed")
        self.assertEqual(r["scores"]["llm"]["failed_discussions"],2)
        self.assertEqual(r["scores"]["llm"]["detection"]["fn"],2)
        self.assertEqual(r["operations"]["llm"]["calls_attempted"],2)
        self.assertEqual(r["adoption"]["decision"],"RETAIN_RULES")

    def test_model_response_filters_unverified_source_and_usage(self):
        response={"choices":[{"message":{"content":json.dumps({"candidates":[
            {"candidate_type":"DECISION","payload":{"title":"Redis","rationale":None,"decided_by":"Alice"},"source_text":"Alice decided to use Redis"},
            {"candidate_type":"DECISION","payload":{"title":"Ghost"},"source_text":"invented"}]})}}],
            "usage":{"prompt_tokens":10,"completion_tokens":5,"total_tokens":15},"model":"mock-model"}
        class Fake:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self):return json.dumps(response).encode()
        with patch("pilot.urllib.request.urlopen",return_value=Fake()) as mocked:
            candidates,meta=api_call("Alice decided to use Redis.","MOCK_NOT_REAL")
        self.assertEqual(mocked.call_count,1)
        self.assertEqual(len(candidates),1)
        self.assertEqual(meta["filtered_candidates"],1)
        self.assertEqual(meta["usage"]["total_tokens"],15)

    def test_modified_predictions_after_scoring_block_reveal(self):
        self.freeze();r=run_blind(self.w,"tamper",rules_only=True)
        score_blind(self.w,"tamper","TEST_SCORER");interpret(self.w,"tamper","Test")
        p=r/"blind"/"pipeline-X.json"
        with p.open("a",encoding="utf-8") as f:f.write(" ")
        with self.assertRaisesRegex(ValueError,"changed after scoring"):reveal(self.w,"tamper")

    def test_adoption_threshold(self):
        def scores(p):
            return {"failed_discussions":0,"fields":{f:{"precision":p,"recall":1} for f in ("title","decided_by")}}
        t={"llm":[{"calls_attempted":1}]}
        self.assertEqual(adoption({"rules":scores(.75),"llm":scores(.9)},t,1)["decision"],"LLM_ELIGIBLE_UNDER_PROTOCOL")
        self.assertEqual(adoption({"rules":scores(.75),"llm":scores(.79)},t,1)["decision"],"RETAIN_RULES")


class HumanStudyTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.w=Path(self.temp.name)
        self.r=self.w/"review.csv";self.m=self.w/"minutes.csv"
        self.r.write_text("participant_code,itemset_id,condition,order,elapsed_seconds,tp,fp,fn,candidates_reviewed,confirmed,rejected,confirmed_with_original,edited,notes\n"
            "TEST_R,SYNTHETIC,manual,1,100,8,0,0,,,,,,mock\n"
            "TEST_R,SYNTHETIC,review,2,40,8,0,0,10,8,2,6,3,mock\n",encoding="utf-8")
        self.m.write_text("trial_id,group_code,condition,elapsed_seconds,tp,fp,fn,fresh_discussion_confirmed,notes\n"
            "TEST_M,A,minutes,120,4,1,1,yes,mock\n"
            "TEST_M,B,decisiontrace,80,5,0,0,yes,mock\n",encoding="utf-8")

    def test_review_denominator_and_savings(self):
        r=review_report(self.r);self.assertAlmostEqual(r["pooled_time_saved"],.6)
        self.assertEqual(r["gate"]["edit_rate"],.5)
        self.assertTrue(r["time_target_met"])

    def test_minutes_and_report(self):
        m=minutes_report(self.m);self.assertTrue(m["all_trials_premise_met"])
        generate(self.r,self.m,self.w/"results")
        self.assertTrue((self.w/"results"/"human-study-report.md").exists())

    def test_gate_counts_exclude_pending_and_legacy_originals(self):
        result=summarize([
            {"status":"PENDING"},
            {"status":"CONFIRMED","payload":{"title":"new"},"original_payload":{"title":"old"}},
            {"status":"CONFIRMED","payload":{"title":"legacy"},"original_payload":None},
            {"status":"REJECTED"}])
        self.assertEqual(result["candidates_reviewed"],3)
        self.assertEqual(result["confirmed_with_original"],1)
        self.assertEqual(result["edited"],1)
        self.assertEqual(result["edit_rate"],1)

    def test_empty_data_rejected(self):
        self.r.write_text(self.r.read_text().splitlines()[0]+"\n")
        with self.assertRaisesRegex(ValueError,"no observations"):
            review_report(self.r)

    def test_incomplete_pair_rejected(self):
        self.r.write_text("\n".join(self.r.read_text().splitlines()[:2])+"\n")
        with self.assertRaisesRegex(ValueError,"Incomplete paired"):
            review_report(self.r)


if __name__=="__main__":
    unittest.main()
