import hashlib
import os
import tempfile
from pathlib import Path
from unittest import mock

from app import create_app
from app.datasets import DATASETS
from app.db import TASK_TABLES, connect_dataset, get_schema_tables
from app.extra_tasks import NEW_TASKS
from app.more_tasks import MORE_TASKS
from app.sakila_tasks import SAKILA_TASKS
from app.practice_tasks import PRACTICE_TASKS
from app.cinema_tasks import CINEMA_TASKS
from app.seed import TASKS, TOPICS, topic_dataset
from app.sql_runner import run_query, run_script


EXPECTED_COLUMNS = {
    "customers-brazil": ["CustomerId", "FirstName", "LastName", "City", "Email"],
    "longest-tracks": ["TrackId", "TrackName", "DurationMinutes", "SizeMiB"],
    "invoices-2012": ["InvoiceId", "InvoiceDate", "BillingCity", "Total", "TotalWithMarkup"],
    "love-tracks": ["TrackId", "TrackName", "Composer", "UnitPrice"],
    "tracks-albums-artists": ["TrackId", "TrackName", "AlbumTitle", "ArtistName", "UnitPrice"],
    "playlist-track-counts": ["PlaylistId", "PlaylistName", "TrackCount"],
    "employee-managers": ["EmployeeId", "EmployeeName", "ManagerId", "ManagerName"],
    "loyal-customers": ["CustomerId", "CustomerName", "InvoiceCount", "TotalSpent"],
    "longer-than-average": ["TrackId", "TrackName", "Milliseconds"],
    "top-customers-cte": ["CustomerId", "CustomerName", "InvoiceCount", "TotalSpent"],
    "top-tracks-per-genre": ["GenreId", "GenreName", "TrackId", "TrackName", "Milliseconds", "DurationRank"],
    "monthly-running-revenue": ["Month", "InvoiceCount", "Revenue", "RunningTotal"],
}
DESCRIBED_TASKS = NEW_TASKS + MORE_TASKS + SAKILA_TASKS + PRACTICE_TASKS + CINEMA_TASKS
EXPECTED_COLUMNS.update({task["slug"]: task["expected_columns"] for task in DESCRIBED_TASKS})
EXPECTED_ROWS = {task["slug"]: task["expected_rows"] for task in DESCRIBED_TASKS}
EXPECTED_ROWS.update({
    "customers-brazil": 5,
    "longest-tracks": 15,
    "invoices-2012": 15,
    "love-tracks": 20,
    "tracks-albums-artists": 25,
    "playlist-track-counts": 18,
    "employee-managers": 8,
    "loyal-customers": 14,
    "longer-than-average": 20,
    "top-customers-cte": 10,
    "top-tracks-per-genre": 73,
    "monthly-running-revenue": 60,
})


EXPECTED_TOPIC_COUNT = 36
EXPECTED_TASK_COUNT = 145


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def validate(app):
    with app.app_context():
        for dataset in DATASETS.values():
            path = Path(app.config[dataset.config_key])
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            require(
                digest == dataset.sha256,
                f"SHA-256 {dataset.file_name} не совпадает с поставляемой версией базы.",
            )
            connection = connect_dataset(dataset.slug)
            try:
                integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
                require(integrity == "ok", f"{dataset.file_name} integrity_check: {integrity}")
                foreign_key_errors = connection.execute("PRAGMA foreign_key_check").fetchall()
                require(not foreign_key_errors, f"{dataset.file_name} foreign_key_check: {foreign_key_errors}")
                actual_tables = {
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table'"
                    )
                }
                missing = set(dataset.schema_order) - actual_tables
                require(not missing, f"{dataset.file_name}: отсутствуют таблицы {sorted(missing)}")
            finally:
                connection.close()
            tables = get_schema_tables(dataset=dataset.slug)
            print(f"{dataset.title}: integrity_check = ok, foreign_key_check = ok, SHA-256 = ok")
            print("  Таблицы:", ", ".join(f"{t['name']} ({t['row_count']})" for t in tables))

        task_slugs = {task["slug"] for task in TASKS}
        require(len(TOPICS) == EXPECTED_TOPIC_COUNT,
                f"Ожидалось {EXPECTED_TOPIC_COUNT} тем, получено {len(TOPICS)}")
        require(len(TASKS) == EXPECTED_TASK_COUNT and len(task_slugs) == EXPECTED_TASK_COUNT,
                f"Нужно {EXPECTED_TASK_COUNT} уникальных заданий.")
        require(set(TASK_TABLES) == task_slugs, "TASK_TABLES не покрывает каталог заданий.")
        require(set(EXPECTED_COLUMNS) == task_slugs, "EXPECTED_COLUMNS не покрывает каталог.")
        require(set(EXPECTED_ROWS) == task_slugs, "EXPECTED_ROWS не покрывает каталог.")

        for task in TASKS:
            dataset = topic_dataset(task["topic"])
            if task.get("kind") == "modify":
                result = run_script(task["solution"], task["check"], 200, dataset=dataset)
                require(result.changed_rows is not None, task["slug"])
            else:
                result = run_query(task["solution"], 200, dataset=dataset)
            require(result.status == "ok", (task["slug"], result.error_message))
            require(not result.result_overflow, task["slug"])
            require(result.columns == EXPECTED_COLUMNS[task["slug"]], result.columns)
            require(
                result.row_count == EXPECTED_ROWS[task["slug"]],
                f"{task['slug']}: ожидалось {EXPECTED_ROWS[task['slug']]} строк, "
                f"получено {result.row_count}.",
            )
            print(f"OK [{dataset}] {task['slug']}: {result.row_count} строк")


def main():
    with tempfile.TemporaryDirectory() as directory:
        with mock.patch.dict(os.environ, {"SECRET_KEY": "validation-secret-key-0123456789abcdef"}):
            app = create_app({
                "TESTING": True,
                "DATABASE": str(Path(directory) / "app.db"),
            })
            with app.test_request_context():
                validate(app)
    print(
        f"Все {len(DATASETS)} учебные базы и все {EXPECTED_TASK_COUNT} эталонных решений проверены; "
        "рабочая история не изменена."
    )


if __name__ == "__main__":
    main()
