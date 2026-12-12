import hashlib
import os
import tempfile
from pathlib import Path
from unittest import mock

from app import create_app
from app.db import SCHEMA_ORDER, TASK_TABLES, connect_chinook, get_schema_tables
from app.extra_tasks import NEW_TASKS
from app.seed import TASKS, TOPICS
from app.sql_runner import run_query


EXPECTED_CHINOOK_SHA256 = "d6c11e2ccda2a36883af57f031f76fbd55e247f3be1710c4c8aaa72ec06a18cb"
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
EXPECTED_COLUMNS.update({task["slug"]: task["expected_columns"] for task in NEW_TASKS})
EXPECTED_ROWS = {task["slug"]: task["expected_rows"] for task in NEW_TASKS}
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


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def validate(app):
    with app.app_context():
        chinook_path = Path(app.config["CHINOOK_DATABASE"])
        digest = hashlib.sha256(chinook_path.read_bytes()).hexdigest()
        require(
            digest == EXPECTED_CHINOOK_SHA256,
            "SHA-256 Chinook не совпадает с поставляемой версией базы.",
        )

        connection = connect_chinook()
        try:
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            require(integrity == "ok", f"integrity_check: {integrity}")
            foreign_key_errors = connection.execute("PRAGMA foreign_key_check").fetchall()
            require(not foreign_key_errors, f"foreign_key_check: {foreign_key_errors}")
            actual_tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
            missing = set(SCHEMA_ORDER) - actual_tables
            require(not missing, f"Отсутствуют таблицы: {sorted(missing)}")
        finally:
            connection.close()

        task_slugs = {task["slug"] for task in TASKS}
        require(len(TOPICS) == 5, f"Ожидалось 5 тем, получено {len(TOPICS)}")
        require(len(TASKS) == 25 and len(task_slugs) == 25, "Нужно 25 уникальных заданий.")
        require(set(TASK_TABLES) == task_slugs, "TASK_TABLES не покрывает каталог заданий.")
        require(set(EXPECTED_COLUMNS) == task_slugs, "EXPECTED_COLUMNS не покрывает каталог.")
        require(set(EXPECTED_ROWS) == task_slugs, "EXPECTED_ROWS не покрывает каталог.")

        tables = get_schema_tables()
        print("Chinook: integrity_check = ok, foreign_key_check = ok, SHA-256 = ok")
        print("Таблицы:", ", ".join(f"{t['name']} ({t['row_count']})" for t in tables))

        for task in TASKS:
            result = run_query(task["solution"], 200)
            require(result.status == "ok", (task["slug"], result.error_message))
            require(not result.result_overflow, task["slug"])
            require(result.columns == EXPECTED_COLUMNS[task["slug"]], result.columns)
            require(
                result.row_count == EXPECTED_ROWS[task["slug"]],
                f"{task['slug']}: ожидалось {EXPECTED_ROWS[task['slug']]} строк, "
                f"получено {result.row_count}.",
            )
            print(f"OK {task['slug']}: {result.row_count} строк")


def main():
    with tempfile.TemporaryDirectory() as directory:
        with mock.patch.dict(os.environ, {"SECRET_KEY": "validation-secret-key-0123456789abcdef"}):
            app = create_app({
                "TESTING": True,
                "DATABASE": str(Path(directory) / "app.db"),
            })
            validate(app)
    print("Учебная база и все 25 эталонных запросов проверены; рабочая история не изменена.")


if __name__ == "__main__":
    main()
