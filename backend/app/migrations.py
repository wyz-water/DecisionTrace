"""Upgrade old SQLite prototypes without inventing missing historical data."""
from sqlalchemy import inspect, text

ADDITIONS = {
    "candidates": {
        "original_payload": "TEXT", "extraction_method": "VARCHAR(30)",
        "reviewed_at": "VARCHAR",
    },
    "decisions": {
        "decided_by": "VARCHAR(80)",
        "teacher_status": "VARCHAR(20)",
        "superseded_by_decision_id": "INTEGER REFERENCES decisions(id)",
        "chain_id": "INTEGER REFERENCES chains(id)",
        # Only new decisions have a known creation time.
        "created_at": "VARCHAR",
        "source_candidate_id": "INTEGER REFERENCES candidates(id)",
        "verdict_at": "VARCHAR",
    },
    "commitments": {"chain_id": "INTEGER REFERENCES chains(id)"},
}


def migrate_sqlite(engine):
    if engine.dialect.name != "sqlite":
        raise RuntimeError("Part III additive migration supports SQLite only")
    # A savepoint also covers ALTER TABLE on sqlite3 versions that don't
    # implicitly begin a transaction for DDL.
    with engine.begin() as conn, conn.begin_nested():
        for table, columns in ADDITIONS.items():
            present = {col["name"] for col in inspect(conn).get_columns(table)}
            for column, declaration in columns.items():
                if column not in present:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}"))

        # Old discussion deletion left candidate IDs behind. An ID alone
        # cannot establish provenance once SQLite has reused it.
        conn.execute(text("""
            UPDATE decisions SET source_candidate_id = NULL
            WHERE source_candidate_id IS NOT NULL
              AND NOT EXISTS (
                SELECT 1 FROM candidates AS c
                WHERE c.id = decisions.source_candidate_id
                  AND c.project_id = decisions.project_id
                  AND c.discussion_id = decisions.source_discussion_id
              )
        """))
