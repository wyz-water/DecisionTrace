"""Part III regression suite. The HTTP cases use isolated in-memory SQLite."""
import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.main import app
from app.services.extractor import rule_based_extract, extract_candidates, _normalize
from app.services.evaluation import score_type, fixed_unit_agreement, verification_rates


class Part3ApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        def get_test_db():
            with Session() as db:
                yield db
        app.dependency_overrides[get_db] = get_test_db
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.addCleanup(app.dependency_overrides.clear)
        self.addCleanup(self.engine.dispose)
        self.project = self.post("/projects", {"name": "Part III test"})["id"]
        self.decision = self.post("/decisions", {"project_id": self.project,
            "title": "SQLite", "rationale": "simple deployment"})["id"]
        self.chain = self.post("/chains", {"project_id": self.project, "decision_id": self.decision})["id"]

    def post(self, path, body=None, status=200):
        r = self.client.post(path, json=body)
        self.assertEqual(r.status_code, status, r.text)
        return r.json()

    def approve(self, node=None):
        self.post(f"/chains/{self.chain}/submit")
        return self.post(f"/chains/{self.chain}/teacher-action",
                         {"status": "APPROVED", "decision_id": node or self.decision})

    def task(self, name):
        return self.post(f"/chains/{self.chain}/tasks", {"owner": name, "description": name})["id"]

    def edge(self, a, b, status=201):
        return self.post(f"/chains/{self.chain}/dependencies", {
            "project_id": self.project, "predecessor_commitment_id": a,
            "successor_commitment_id": b}, status)

    def test_unsubmitted_cannot_receive_verdict(self):
        self.post(f"/chains/{self.chain}/teacher-action", {"status": "APPROVED"}, 400)

    def test_approved_chain_all_nodes_locked(self):
        other = self.post(f"/chains/{self.chain}/nodes", {"title": "Redis"})["id"]
        self.approve()
        for node in [self.decision, other]:
            r = self.client.patch(f"/decisions/{node}", json={"title": "tampered"})
            self.assertEqual(r.status_code, 400)
        self.assertTrue(self.client.get(f"/chains/{self.chain}").json()["nodes"][0]["verdict_at"])

    def test_default_task_attaches_to_approved_older_node(self):
        latest = self.post(f"/chains/{self.chain}/nodes", {"title": "Redis"})["id"]
        self.approve()
        task = self.task("Alice")
        result = self.client.get(f"/chains/{self.chain}/execution?decision_id={self.decision}").json()
        self.assertEqual([t["id"] for t in result["tasks"]], [task])
        self.assertEqual(self.client.get(f"/chains/{self.chain}/execution?decision_id={latest}").json()["tasks"], [])

    def test_create_delete_dependencies_and_compute_waiting(self):
        self.approve()
        a, b = self.task("A"), self.task("B")
        self.edge(a, b)
        board = self.client.get(f"/chains/{self.chain}/execution").json()
        self.assertEqual([x["id"] for x in board["tasks"]], [a, b])
        self.assertEqual(board["tasks"][1]["state"], "WAITING")
        self.assertEqual(self.client.delete(f"/chains/{self.chain}/dependencies/{a}/{b}").status_code, 200)
        board = self.client.get(f"/chains/{self.chain}/execution").json()
        self.assertEqual(board["edges"], [])
        self.assertTrue(all(t["state"] == "READY" for t in board["tasks"]))

    def test_duplicate_self_and_cycle_rejected(self):
        self.approve()
        a, b, c = [self.task(x) for x in "ABC"]
        self.edge(a,b)
        self.edge(b,c)
        self.edge(a,b,409)
        self.edge(a,a,409)
        self.edge(c,a,409)
        board = self.client.get(f"/chains/{self.chain}/execution").json()
        self.assertFalse(board["has_cycles"])
        self.assertEqual(len(board["edges"]),2)

    def test_cross_chain_edge_rejected(self):
        self.approve()
        a = self.task("A")
        d = self.post("/decisions", {"project_id":self.project,"title":"Other","rationale":"other"})["id"]
        c = self.post("/chains",{"project_id":self.project,"decision_id":d})["id"]
        self.post(f"/chains/{c}/submit")
        self.post(f"/chains/{c}/teacher-action",{"status":"APPROVED"})
        b = self.post(f"/chains/{c}/tasks",{"owner":"B","description":"B"})["id"]
        self.edge(a,b,400)

    def test_completed_task_cannot_reopen(self):
        self.approve()
        task = self.task("A")
        self.assertEqual(self.client.patch(f"/commitments/{task}/status", json={"status":"COMPLETED"}).status_code,200)
        self.assertEqual(self.client.patch(f"/commitments/{task}/status", json={"status":"OPEN"}).status_code,400)

    def test_candidate_provenance_and_repeat_extraction(self):
        disc = self.post("/discussions", {"project_id": self.project,"title":"Test","content":"Alice decided to use Redis."})["id"]
        with patch.dict(os.environ, {"DECISIONTRACE_EXTRACTION_MODE":"rules"}):
            result = self.post(f"/candidates/extract/{disc}")
            c = result["candidates"][0]
            self.assertEqual(c["extraction_method"],"rules")
            self.assertEqual(c["original_payload"]["title"],"Redis")
            revised = dict(c["payload"], title="Redis cache")
            updated = self.client.patch(f"/candidates/{c['id']}",json={"payload":revised}).json()
            self.assertEqual(updated["original_payload"]["title"],"Redis")
            self.assertEqual(self.post(f"/candidates/extract/{disc}")["created"],0)
            confirmed = self.post(f"/candidates/{c['id']}/confirm")
        self.assertIsNotNone(confirmed["candidate"]["reviewed_at"])
        records = self.client.get(f"/decisions?project_id={self.project}").json()
        self.assertEqual(next(x for x in records if x["id"] == confirmed["created_id"])["source_candidate_id"],c["id"])

    def test_person_filter_before_paging(self):
        disc = self.post("/discussions", {"project_id":self.project, "title":"Test",
            "content":"Alice decided to use Redis. Bob decided to use React. Alice decided to use SQLite."})["id"]
        with patch.dict(os.environ, {"DECISIONTRACE_EXTRACTION_MODE":"rules"}):
            self.post(f"/candidates/extract/{disc}")
        result = self.client.get(f"/candidates?project_id={self.project}&decided_by=Alice&limit=1&offset=1").json()
        self.assertEqual(result["total"],2)
        self.assertEqual(len(result["items"]),1)
        self.assertEqual(result["items"][0]["payload"]["decided_by"],"Alice")


class Part3EvaluationTests(unittest.TestCase):
    def test_negative_chinese_not_extracted(self):
        self.assertEqual(rule_based_extract("我们尚未决定采用 Redis。"), [])
        self.assertEqual(rule_based_extract("王芳没有决定采用 Redis。"), [])

    def test_chinese_reason_preserved(self):
        r = rule_based_extract("我们决定采用 SQLite，因为部署简单。")[0]
        self.assertEqual(r["payload"]["title"], "SQLite")
        self.assertEqual(r["payload"]["rationale"], "部署简单")
        self.assertIsNone(r["payload"]["decided_by"])

    def test_grounding_validation(self):
        bad = [{"candidate_type":"DECISION","payload":{"title":"Redis"},"source_text":"Invented source"}]
        self.assertEqual(_normalize(bad,"Real discussion"),[])

    def test_mode_explicit_and_fallback_marked(self):
        with patch("app.services.extractor._extract_via_llm", return_value=None):
            r = extract_candidates("Alice decided to use Redis.", mode="llm")
        self.assertEqual(r[0]["extraction_method"], "fallback_rules")

    def test_field_metrics_do_not_hide_wrong_maker(self):
        gold = {"type":"DECISION","span":"Alice decided to use Redis","fields":{"title":"Redis","decided_by":"Alice"}}
        pred = dict(gold, fields={"title":"SQLite","decided_by":"Bob"})
        scores = score_type([gold],[pred],"DECISION",gold["span"])
        self.assertEqual(scores["precision"],1)
        self.assertEqual(scores["field_metrics"]["decided_by"]["precision"],0)
        self.assertEqual(scores["field_metrics"]["title"]["recall"],0)

    def test_fixed_unit_agreement_includes_both_negative(self):
        r = fixed_unit_agreement({"a":1,"b":0,"c":0,"d":1},{"a":1,"b":0,"c":1,"d":0})
        self.assertEqual(r["neither"],1)
        self.assertEqual(r["n"],4)
        self.assertEqual(r["cohens_kappa"],0)

    def test_edit_rate_uses_original(self):
        r = verification_rates([{"status":"CONFIRMED","original_payload":{"title":"A"},"payload":{"title":"B"}},
                               {"status":"CONFIRMED","original_payload":{"title":"C"},"payload":{"title":"C"}}])
        self.assertEqual(r["edit_rate"],0.5)
        self.assertEqual(r["edit_rate_denominator"],2)


if __name__ == "__main__":
    unittest.main()
