"""Deletion contracts with SQLite foreign-key enforcement enabled."""
import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


class DeletionTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        self.addCleanup(self.engine.dispose)
        with self.engine.begin() as conn:
            conn.exec_driver_sql("PRAGMA foreign_keys = ON")
            Base.metadata.create_all(conn)

        def session():
            with Session(self.engine) as db:
                yield db

        overrides = patch.dict(app.dependency_overrides, {get_db: session})
        overrides.start()
        self.addCleanup(overrides.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def post(self, path, body=None, status=200):
        response = self.client.post(path, json=body)
        self.assertEqual(response.status_code, status, response.text)
        return response.json()

    def extract(self, project_id, topic):
        discussion = self.post("/discussions", {
            "project_id": project_id, "title": topic,
            "content": f"Alice decided to use {topic} because it is fast.",
        })
        with patch.dict(os.environ, {"DECISIONTRACE_EXTRACTION_MODE": "rules"}):
            result = self.post(f"/candidates/extract/{discussion['id']}")
        return discussion["id"], result["candidates"][0]["id"]

    def populated_project(self, name):
        project = self.post("/projects", {"name": name})
        discussion, candidate = self.extract(project["id"], "Redis")
        decision = self.post(f"/candidates/{candidate}/confirm")["created_id"]
        edited = self.client.patch(f"/decisions/{decision}", json={"title": "Redis cache"})
        self.assertEqual(edited.status_code, 200, edited.text)
        chain = self.post("/chains", {"project_id": project["id"], "decision_id": decision})
        path = f"/chains/{chain['id']}"
        self.post(path + "/comments", {"decision_id": decision, "text": "Use this"})
        self.post(path + "/submit")
        self.post(path + "/teacher-action", {
            "status": "APPROVED", "decision_id": decision, "note": "Proceed",
        })
        a, b = [
            self.post(path + "/tasks", {"owner": name, "description": task})["id"]
            for task in ("Build", "Test")
        ]
        self.post(path + "/dependencies", {
            "project_id": project["id"],
            "predecessor_commitment_id": a, "successor_commitment_id": b,
        }, status=201)
        done = self.client.patch(f"/commitments/{a}/status", json={"status": "COMPLETED"})
        self.assertEqual(done.status_code, 200, done.text)
        return project, discussion, decision

    def rows(self):
        with self.engine.connect() as conn:
            return {
                table.name: conn.execute(select(table).order_by(table.c.id)).all()
                for table in Base.metadata.sorted_tables
            }

    def test_delete_project_cascades_only_within_the_selected_group(self):
        self.populated_project("Keep")
        before = self.rows()
        self.assertTrue(all(before.values()))
        target, _, _ = self.populated_project("Delete")
        path = f"/projects/{target['id']}"
        response = self.client.delete(path)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), target)
        self.assertEqual(self.rows(), before)
        self.assertEqual(self.client.delete(path).status_code, 404)

    def test_delete_discussion_preserves_approved_history_and_detaches_both_links(self):
        project, discussion, decision = self.populated_project("Keep")
        before = self.rows()
        response = self.client.delete(f"/discussions/{discussion}")
        self.assertEqual(response.status_code, 200, response.text)
        after = self.rows()
        self.assertFalse(after["discussions"])
        self.assertFalse(after["candidates"])
        for name in before.keys() - {"decisions", "discussions", "candidates"}:
            self.assertEqual(before[name], after[name], name)

        # A new group can now receive the same SQLite IDs.
        other = self.post("/projects", {"name": "Other"})
        self.extract(other["id"], "PostgreSQL")
        records = self.client.get(f"/decisions?project_id={project['id']}").json()
        self.assertEqual(records[0]["id"], decision)
        self.assertEqual(records[0]["teacher_status"], "APPROVED")
        self.assertIsNone(records[0]["source_discussion_id"])
        self.assertIsNone(records[0]["source_candidate_id"])

    def test_block_only_project_with_legacy_history(self):
        project, _, _ = self.populated_project("Legacy")
        before = self.rows()
        with self.engine.begin() as conn:
            conn.exec_driver_sql(
                "CREATE TABLE snapshots (project_id INTEGER REFERENCES projects(id))"
            )
            conn.exec_driver_sql("INSERT INTO snapshots VALUES (?)", (project["id"],))
        self.assertEqual(self.client.delete(f"/projects/{project['id']}").status_code, 409)
        other = self.post("/projects", {"name": "Empty"})
        self.assertEqual(self.client.delete(f"/projects/{other['id']}").status_code, 200)
        self.assertEqual(self.rows(), before)

    def test_discussion_detaches_legacy_argument(self):
        project = self.post("/projects", {"name": "Legacy"})
        discussion, _ = self.extract(project["id"], "Redis")
        with self.engine.begin() as conn:
            conn.exec_driver_sql(
                "CREATE TABLE arguments (project_id INTEGER REFERENCES projects(id), "
                "discussion_id INTEGER REFERENCES discussions(id))"
            )
            conn.exec_driver_sql("INSERT INTO arguments VALUES (?, ?)", (project["id"], discussion))
        self.assertEqual(self.client.delete(f"/discussions/{discussion}").status_code, 200)
        with self.engine.connect() as conn:
            row = conn.exec_driver_sql("SELECT project_id, discussion_id FROM arguments").one()
            self.assertEqual(tuple(row), (project["id"], None))
