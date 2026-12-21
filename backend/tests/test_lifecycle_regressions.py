"""Decision and task lifecycle regressions, isolated from the on-disk database."""
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.decision import Decision
from seed_demo import populate


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        self.Session = sessionmaker(bind=engine)

        def test_db():
            with self.Session() as db:
                yield db

        app.dependency_overrides[get_db] = test_db
        self.addCleanup(app.dependency_overrides.pop, get_db)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.project = self.post("/projects", {"name": "Lifecycle"})["id"]
        self.decision = self.post("/decisions", {
            "project_id": self.project, "title": "SQLite", "rationale": "Offline",
        })["id"]
        chain = self.post("/chains", {"project_id": self.project, "decision_id": self.decision})
        self.path = f"/chains/{chain['id']}"
        self.post(self.path + "/submit")

    def post(self, path, body=None, expected=200):
        response = self.client.post(path, json=body)
        self.assertEqual(response.status_code, expected, response.text)
        return response.json()

    def test_approval_checks_the_selected_decision_before_saving_any_verdict(self):
        newest = self.post(self.path + "/nodes", {"title": "PostgreSQL"})["id"]
        self.post(self.path + "/submit")
        for status in ("REVOKED", "SUPERSEDED"):
            with self.subTest(status=status):
                update = self.client.patch(f"/decisions/{newest}", json={"status": status})
                self.assertEqual(update.status_code, 200)
                for target in (None, newest):
                    self.post(self.path + "/teacher-action", {
                        "decision_id": target, "status": "APPROVED", "note": "Invalid approval",
                    }, 400)
                detail = self.client.get(self.path).json()
                self.assertEqual(detail["annotations"], [])
                self.assertEqual([n["teacher_status"] for n in detail["nodes"]], ["PENDING"] * 2)
                self.assertTrue(all(n["verdict_at"] is None for n in detail["nodes"]))

        self.post(self.path + "/teacher-action", {"decision_id": newest, "note": "Review"})
        result = self.post(self.path + "/teacher-action", {
            "status": "APPROVED", "decision_id": self.decision,
        })
        self.assertEqual([n["teacher_status"] for n in result["nodes"]], ["APPROVED", "REJECTED"])
        self.assertEqual(len(result["annotations"]), 1)

    def approved_tasks(self):
        self.post(self.path + "/teacher-action", {"status": "APPROVED"})
        first, second = [
            self.post(self.path + "/tasks", {"owner": owner, "description": owner})["id"]
            for owner in ("Alice", "Bob")
        ]
        return {
            "project_id": self.project,
            "predecessor_commitment_id": first,
            "successor_commitment_id": second,
        }

    def test_legacy_approval_of_inactive_decision_cannot_gain_tasks_or_edges(self):
        edge = self.approved_tasks()
        for status in ("REVOKED", "SUPERSEDED"):
            with self.subTest(status=status):
                with self.Session.begin() as db:
                    db.get(Decision, self.decision).status = status
                for target in (None, self.decision):
                    self.post(self.path + "/tasks", {
                        "decision_id": target, "owner": "Carol", "description": "Demo",
                    }, 400)
                self.post(self.path + "/dependencies", edge, 400)
                board = self.client.get(self.path + "/execution").json()
                self.assertEqual(len(board["tasks"]), 2)
                self.assertEqual(board["edges"], [])

    def test_out_of_order_check_persists_until_prerequisite_finishes(self):
        edge = self.approved_tasks()
        self.post(self.path + "/dependencies", edge, 201)
        first = edge["predecessor_commitment_id"]
        second = edge["successor_commitment_id"]

        def update(task, status):
            response = self.client.patch(f"/commitments/{task}/status", json={"status": status})
            self.assertEqual(response.status_code, 200)
            return self.client.get(self.path + "/execution").json()

        board = update(second, "IN_PROGRESS")
        self.assertEqual(board["checks"][0]["type"], "out_of_order")
        board = update(second, "COMPLETED")
        for status in ("OPEN", "DELAYED", "BLOCKED"):
            if status != "OPEN":
                board = update(first, status)
            self.assertEqual(board["tasks"][1]["state"], "DONE")
            check, = board["checks"]
            self.assertEqual(check["type"], "out_of_order")
            self.assertEqual(check["task_id"], second)
            self.assertIn("completed before Alice finished", check["message"])
        self.assertEqual(update(first, "COMPLETED")["checks"], [])


class DemoTests(unittest.TestCase):
    def test_seed_references_match_their_decision_chains(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        with engine.begin() as connection:
            populate(connection.connection.driver_connection)
            self.assertEqual(connection.exec_driver_sql("PRAGMA foreign_key_check").all(), [])
            for table in ("chain_comments", "chain_annotations", "commitments"):
                wrong_chain = connection.exec_driver_sql(f"""
                    SELECT r.id FROM {table} r JOIN decisions d ON d.id = r.decision_id
                    WHERE r.chain_id IS NOT d.chain_id
                """)
                self.assertEqual(wrong_chain.all(), [], table)
