import sqlite3
import time

from flask import current_app

from .db import connect_chinook
from .models import QueryResult


ALLOWED_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
}

BLOCKED_FUNCTIONS = {
    "load_extension",
    "readfile",
    "writefile",
    "edit",
    "zipfile",
}


def _value_size(value) -> int:
    if value is None:
        return 0
    if isinstance(value, str):
        return len(value.encode("utf-8"))
    if isinstance(value, bytes):
        return len(value)
    return 8


def _authorizer(action, arg1, arg2, _db_name, _source):
    if action not in ALLOWED_ACTIONS:
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION:
        function_name = str(arg2 or arg1 or "").lower()
        if function_name in BLOCKED_FUNCTIONS:
            return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def run_query(sql: str, row_limit: int | None = None) -> QueryResult:
    started = time.perf_counter()
    limit = min(
        row_limit or current_app.config["SQL_ROW_LIMIT"],
        current_app.config["SQL_ROW_LIMIT"],
    )
    sql = sql.strip()

    if not sql:
        return QueryResult(status="rejected", error_message="Введите SQL-запрос.")
    if len(sql) > current_app.config["SQL_MAX_LENGTH"]:
        return QueryResult(
            status="rejected",
            error_message="Запрос превышает 20 000 символов.",
        )

    connection = None
    try:
        connection = connect_chinook()
        if hasattr(connection, "setlimit"):
            connection.setlimit(
                sqlite3.SQLITE_LIMIT_LENGTH,
                current_app.config["SQL_VALUE_MAX_BYTES"],
            )
            connection.setlimit(
                sqlite3.SQLITE_LIMIT_SQL_LENGTH,
                current_app.config["SQL_MAX_LENGTH"],
            )
        connection.set_authorizer(_authorizer)
        deadline = time.monotonic() + current_app.config["SQL_TIMEOUT_SECONDS"]
        connection.set_progress_handler(
            lambda: 1 if time.monotonic() > deadline else 0,
            1000,
        )
        cursor = connection.cursor()
        cursor.execute(sql)
        if cursor.description is None:
            return QueryResult(
                status="rejected",
                error_message="Разрешён только запрос, возвращающий результат.",
            )
        columns = [item[0] for item in cursor.description]
        if len(columns) > 50:
            return QueryResult(
                columns=columns,
                status="limit_exceeded",
                error_message="Разрешено не больше 50 столбцов.",
            )
        rows = []
        total_bytes = 0
        row_overflow = False
        byte_overflow = False
        while True:
            row = cursor.fetchone()
            if row is None:
                break
            if len(rows) >= limit:
                row_overflow = True
                break
            row_bytes = sum(_value_size(value) for value in row)
            if total_bytes + row_bytes > current_app.config["SQL_RESULT_MAX_BYTES"]:
                byte_overflow = True
                break
            rows.append(row)
            total_bytes += row_bytes
        duration_ms = round((time.perf_counter() - started) * 1000)
        if row_overflow or byte_overflow:
            message = (
                f"Результат превышает {limit} строк."
                if row_overflow
                else "Результат превышает 5 МБ. Ограничьте размер возвращаемых значений."
            )
            return QueryResult(
                columns=columns,
                rows=rows,
                status="limit_exceeded",
                error_message=message,
                row_count=len(rows),
                duration_ms=duration_ms,
                result_overflow=True,
            )
        return QueryResult(
            columns=columns,
            rows=rows,
            row_count=len(rows),
            duration_ms=duration_ms,
        )
    except MemoryError:
        return QueryResult(
            status="limit_exceeded",
            error_message="Результат слишком велик для обработки. Ограничьте запрос.",
            duration_ms=round((time.perf_counter() - started) * 1000),
            result_overflow=True,
        )
    except OSError:
        return QueryResult(
            status="sql_error",
            error_message="Учебная база Chinook недоступна. Проверьте файл data/chinook.db.",
            duration_ms=round((time.perf_counter() - started) * 1000),
        )
    except sqlite3.Error as error:
        duration_ms = round((time.perf_counter() - started) * 1000)
        message = str(error)
        if (
            getattr(error, "sqlite_errorcode", None) == sqlite3.SQLITE_INTERRUPT
            or message.strip().lower() == "interrupted"
        ):
            return QueryResult(
                status="timeout",
                error_message="Время выполнения запроса истекло.",
                duration_ms=duration_ms,
            )
        return QueryResult(
            status="sql_error",
            error_message=message[:400],
            duration_ms=duration_ms,
        )
    finally:
        if connection is not None:
            connection.close()
