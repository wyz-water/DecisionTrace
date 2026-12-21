"""Exercise real app startup against an isolated, pre-chain SQLite database."""
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app import main
from app.database import get_db
from app.migrations import migrate_sqlite


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        self.addCleanup(self.engine.dispose)
        with self.engine.begin() as conn:
            conn.exec_driver_sql("PRAGMA foreign_keys=ON")
            conn.exec_driver_sql("""
                CREATE TABLE decisions (
                    id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL,
                    source_discussion_id INTEGER, title TEXT NOT NULL,
                    rationale TEXT, status TEXT NOT NULL
                )
            """)
            conn.exec_driver_sql("""
                CREATE TABLE commitments (
                    id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL,
                    decision_id INTEGER, owner TEXT, description TEXT, due_date DATE, status TEXT
                )
            """)
            conn.exec_driver_sql("""
                CREATE TABLE candidates (
                    id INTEGER PRIMARY KEY, project_id INTEGER, discussion_id INTEGER,
                    candidate_type TEXT, payload TEXT, source_text TEXT, status TEXT,
                    review_comment TEXT, created_at VARCHAR
                )
            """)
            conn.exec_driver_sql("INSERT INTO decisions VALUES (1, 1, NULL, 'SQLite', 'Local', 'CONFIRMED')")
            conn.exec_driver_sql("INSERT INTO commitments VALUES (1, 1, 1, 'Alice', 'Review', NULL, 'OPEN')")

        def test_db():
            with Session(self.engine) as db:
                yield db

        engine_patch = patch.object(main, "engine", self.engine)
        engine_patch.start()
        self.addCleanup(engine_patch.stop)
        overrides = patch.dict(main.app.dependency_overrides, {get_db: test_db})
        overrides.start()
        self.addCleanup(overrides.stop)

    def test_upgrade_and_restart_preserve_data_without_inventing_history(self):
        with TestClient(main.app) as client:
            old, = client.get("/decisions").json()
            self.assertEqual(old["title"], "SQLite")
            for key in ("decided_by", "created_at", "teacher_status", "chain_id",
                        "source_candidate_id", "superseded_by_decision_id", "verdict_at"):
                self.assertIsNone(old[key])
            project = client.post("/projects", json={"name": "Legacy"}).json()
            self.assertEqual(project["id"], 1)
            chain = client.post("/chains", json={"project_id": 1, "decision_id": 1}).json()
            self.assertEqual(chain["nodes"][0]["id"], 1)
            new = client.post("/decisions", json={
                "project_id": 1, "title": "Add tests", "rationale": "Check upgrades"
            }).json()
            self.assertIsNotNone(new["created_at"])

        with TestClient(main.app) as client:
            rows = {r["id"]: r for r in client.get("/decisions").json()}
            self.assertEqual(rows[1]["chain_id"], chain["id"])
            self.assertEqual(rows[new["id"]], new)
            self.assertEqual(client.get("/candidates?project_id=1").status_code, 200)
        with self.engine.connect() as conn:
            self.assertEqual(conn.exec_driver_sql(
                "SELECT decision_id, owner, chain_id FROM commitments"
            ).one(), (1, "Alice", None))
            self.assertEqual(conn.exec_driver_sql("PRAGMA foreign_key_check").all(), [])

    def test_reused_candidate_id_is_detached_but_valid_links_survive(self):
        main.initialize_database()
        with self.engine.begin() as conn:
            conn.exec_driver_sql("INSERT INTO candidates (id, project_id, discussion_id) VALUES (1, 2, 7)")
            conn.exec_driver_sql("UPDATE decisions SET source_candidate_id = 1")
            conn.exec_driver_sql("""
                INSERT INTO decisions (id, project_id, source_discussion_id, source_candidate_id, title, status)
                VALUES (2, 2, 7, 1, 'Valid', 'CONFIRMED'),
                       (3, 1, 7, 1, 'Other project', 'CONFIRMED'),
                       (4, 2, 8, 1, 'Other discussion', 'CONFIRMED')
            """)
        migrate_sqlite(self.engine)
        with self.engine.connect() as conn:
            self.assertEqual(conn.exec_driver_sql(
                "SELECT source_candidate_id FROM decisions ORDER BY id"
            ).scalars().all(), [None, 1, None, None])
