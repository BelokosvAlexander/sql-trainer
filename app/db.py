import re
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from flask import current_app, g, has_request_context, session

from .datasets import DATASETS, DEFAULT_DATASET, get_dataset
from .extra_tasks import NEW_TASKS
from .more_tasks import MORE_TASKS
from .sakila_tasks import SAKILA_TASKS
from .practice_tasks import PRACTICE_TASKS
from .cinema_tasks import CINEMA_TASKS


SCHEMA_ORDER = list(DATASETS[DEFAULT_DATASET].schema_order)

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
TASK_TABLES.update({task["slug"]: task["tables"] for task in MORE_TASKS})
TASK_TABLES.update({task["slug"]: task["tables"] for task in SAKILA_TASKS})
TASK_TABLES.update({task["slug"]: task["tables"] for task in PRACTICE_TASKS + CINEMA_TASKS})


SQL_LOG_LIMIT = 60
_WHITESPACE = re.compile(r"\s+")


def _mask_parameter(value):
    """Скрывает секреты в журнале SQL: хеши паролей и идентификатор сессии."""
    if isinstance(value, str):
        if value.startswith(("scrypt:", "pbkdf2:")):
            return "‹хеш пароля›"
        if has_request_context() and value and value == session.get("client_id"):
            return "‹client_id›"
        if len(value) > 80:
            return value[:77] + "…"
    return value


def log_sql(database: str, sql: str, parameters=(), duration_ms: float = 0.0) -> None:
    """Добавляет команду в журнал SQL текущей страницы."""
    if not has_request_context():
        return
    entries = g.setdefault("sql_log", [])
    if len(entries) >= SQL_LOG_LIMIT:
        g.sql_log_truncated = True
        return
    if isinstance(parameters, dict):
        shown = {key: _mask_parameter(value) for key, value in parameters.items()}
    else:
        shown = [_mask_parameter(value) for value in parameters]
    entries.append(
        {
            "database": database,
            "sql": _WHITESPACE.sub(" ", sql).strip(),
            "parameters": shown,
            "duration_ms": round(duration_ms, 2),
        }
    )


class LoggingConnection(sqlite3.Connection):
    """Соединение со служебной базой, которое записывает каждую команду
    в журнал страницы. Сам SQL по-прежнему пишется вручную."""

    def execute(self, sql, parameters=(), /):
        started = time.perf_counter()
        try:
            return super().execute(sql, parameters)
        finally:
            log_sql(
                "app.db",
                sql,
                parameters,
                (time.perf_counter() - started) * 1000,
            )


@contextmanager
def transaction(connection: sqlite3.Connection):
    """Явная транзакция: BEGIN IMMEDIATE … COMMIT, при ошибке ROLLBACK."""
    if connection.in_transaction:
        connection.commit()
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield connection
    except BaseException:
        connection.execute("ROLLBACK")
        raise
    else:
        connection.execute("COMMIT")


def get_app_db() -> sqlite3.Connection:
    if "app_db" not in g:
        connection = sqlite3.connect(
            current_app.config["DATABASE"], factory=LoggingConnection
        )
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
    _migrate(connection)
    connection.executescript(schema_path.read_text(encoding="utf-8"))
    seed_database(connection)
    _backfill_solved_tasks(connection)
    connection.commit()


# Столбцы, добавленные после первой версии схемы. Базы, созданные раньше,
# получают их через ALTER TABLE, история при этом сохраняется.
MIGRATION_COLUMNS = [
    (
        "topics",
        "article_id",
        "INTEGER REFERENCES articles(id) ON DELETE SET NULL",
    ),
    (
        "topics",
        "dataset_id",
        "INTEGER REFERENCES datasets(id) ON DELETE RESTRICT",
    ),
    (
        "topics",
        "source",
        "TEXT NOT NULL DEFAULT 'seed' CHECK (source IN ('seed', 'custom'))",
    ),
    (
        "tasks",
        "source",
        "TEXT NOT NULL DEFAULT 'seed' CHECK (source IN ('seed', 'custom'))",
    ),
    (
        "tasks",
        "kind",
        "TEXT NOT NULL DEFAULT 'query' CHECK (kind IN ('query', 'modify'))",
    ),
    ("tasks", "check_sql", "TEXT"),
]


def _migrate(connection: sqlite3.Connection) -> None:
    for table, column, definition in MIGRATION_COLUMNS:
        existing = {
            row[1] for row in connection.execute(f"PRAGMA table_info([{table}])")
        }
        if existing and column not in existing:
            connection.execute(
                f"ALTER TABLE [{table}] ADD COLUMN [{column}] {definition}"
            )


def _backfill_solved_tasks(connection: sqlite3.Connection) -> None:
    """Переносит в solved_tasks верные решения, сделанные до появления триггера."""
    connection.execute(
        """
        INSERT OR IGNORE INTO solved_tasks (
            client_id, task_id, attempt_id, attempts_to_solve, solved_at
        )
        SELECT a.client_id, a.task_id, a.id,
               (SELECT COUNT(*) FROM attempts c
                WHERE c.client_id = a.client_id AND c.task_id = a.task_id
                  AND c.action = 'check' AND c.id <= a.id),
               a.created_at
        FROM attempts AS a
        WHERE a.is_correct = 1
          AND a.id = (SELECT MIN(f.id) FROM attempts f
                      WHERE f.client_id = a.client_id AND f.task_id = a.task_id
                        AND f.is_correct = 1)
        """
    )


def init_app(app) -> None:
    app.teardown_appcontext(close_app_db)


def dataset_label(slug: str | None, mode: str = "только чтение") -> str:
    return f"{get_dataset(slug).file_name} · {mode}"


def connect_dataset(slug: str | None = None) -> sqlite3.Connection:
    """Соединение с учебной базой только на чтение."""
    dataset = get_dataset(slug)
    path = Path(current_app.config[dataset.config_key]).resolve(strict=True)
    connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA trusted_schema = OFF")
    connection.enable_load_extension(False)
    return connection


def connect_chinook() -> sqlite3.Connection:
    return connect_dataset("chinook")


def connect_app_readonly() -> sqlite3.Connection:
    """Отдельное соединение со служебной базой только на чтение (SQL-консоль)."""
    path = Path(current_app.config["DATABASE"]).resolve(strict=True)
    connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    connection.execute("PRAGMA query_only = ON")
    connection.execute("PRAGMA trusted_schema = OFF")
    connection.enable_load_extension(False)
    return connection


def get_schema_tables(
    task_slug: str | None = None, dataset: str | None = None
) -> list[dict]:
    wanted = TASK_TABLES.get(task_slug) if task_slug else None
    connection = connect_dataset(dataset)
    try:
        names = wanted or get_dataset(dataset).schema_order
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
