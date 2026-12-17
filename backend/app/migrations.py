"""Add nullable Part III columns to existing SQLite prototype databases."""
from sqlalchemy import inspect, text

ADDITIONS = {
    "candidates": {
        "original_payload": "TEXT", "extraction_method": "VARCHAR(30)",
        "reviewed_at": "VARCHAR",
    },
    "decisions": {"source_candidate_id": "INTEGER REFERENCES candidates(id)", "verdict_at": "VARCHAR"},
}


def migrate_sqlite(engine):
    if engine.dialect.name != "sqlite":
        raise RuntimeError("Part III additive migration supports SQLite only")
    with engine.begin() as conn:
        for table, columns in ADDITIONS.items():
            present = {col["name"] for col in inspect(conn).get_columns(table)}
            for column, declaration in columns.items():
                if column not in present:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}"))
