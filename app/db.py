import sqlite3
from pathlib import Path

from flask import current_app, g

from .extra_tasks import NEW_TASKS


SCHEMA_ORDER = [
    "artists",
    "albums",
    "genres",
    "media_types",
    "tracks",
    "playlists",
    "playlist_track",
    "employees",
    "customers",
    "invoices",
    "invoice_items",
]

TASK_TABLES = {
    "customers-brazil": ["customers"],
    "longest-tracks": ["tracks"],
    "invoices-2012": ["invoices"],
    "love-tracks": ["tracks"],
    "tracks-albums-artists": ["tracks", "albums", "artists"],
    "playlist-track-counts": ["playlists", "playlist_track"],
    "employee-managers": ["employees"],
    "loyal-customers": ["customers", "invoices"],
    "longer-than-average": ["tracks"],
    "top-customers-cte": ["customers", "invoices"],
    "top-tracks-per-genre": ["tracks", "genres"],
    "monthly-running-revenue": ["invoices"],
}
TASK_TABLES.update({task["slug"]: task["tables"] for task in NEW_TASKS})


def get_app_db() -> sqlite3.Connection:
    if "app_db" not in g:
        connection = sqlite3.connect(current_app.config["DATABASE"])
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 2000")
        g.app_db = connection
    return g.app_db


def close_app_db(_error=None) -> None:
    connection = g.pop("app_db", None)
    if connection is not None:
        connection.close()


def init_app_db() -> None:
    from .seed import seed_database

    connection = get_app_db()
    schema_path = Path(__file__).with_name("schema.sql")
    connection.executescript(schema_path.read_text(encoding="utf-8"))
    seed_database(connection)
    connection.commit()


def init_app(app) -> None:
    app.teardown_appcontext(close_app_db)


def connect_chinook() -> sqlite3.Connection:
    path = Path(current_app.config["CHINOOK_DATABASE"]).resolve(strict=True)
    connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA trusted_schema = OFF")
    connection.enable_load_extension(False)
    return connection


def get_schema_tables(task_slug: str | None = None) -> list[dict]:
    wanted = TASK_TABLES.get(task_slug) if task_slug else None
    connection = connect_chinook()
    try:
        names = wanted or SCHEMA_ORDER
        tables = []
        for name in names:
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                (name,),
            ).fetchone()
            if not exists:
                continue
            columns = [
                {
                    "name": row[1],
                    "type": row[2],
                    "notnull": row[3],
                    "pk": row[5],
                }
                for row in connection.execute(f"PRAGMA table_info([{name}])")
            ]
            foreign_keys = [
                {
                    "from": row[3],
                    "to_table": row[2],
                    "to_column": row[4],
                }
                for row in connection.execute(f"PRAGMA foreign_key_list([{name}])")
            ]
            row_count = connection.execute(
                f"SELECT COUNT(*) FROM [{name}]"
            ).fetchone()[0]
            tables.append(
                {
                    "name": name,
                    "columns": columns,
                    "foreign_keys": foreign_keys,
                    "row_count": row_count,
                }
            )
        return tables
    finally:
        connection.close()
