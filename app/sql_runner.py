import sqlite3
import time

from flask import current_app

from .db import connect_app_readonly, connect_dataset, log_sql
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


# Песочница разрешает изменение данных и структуры, но только в копии базы
# в памяти. ATTACH, VACUUM INTO, PRAGMA, триггеры и расширения запрещены:
# всё, что не входит в белый список, отклоняется.
SANDBOX_ACTIONS = ALLOWED_ACTIONS | {
    sqlite3.SQLITE_INSERT,
    sqlite3.SQLITE_UPDATE,
    sqlite3.SQLITE_DELETE,
    sqlite3.SQLITE_CREATE_TABLE,
    sqlite3.SQLITE_CREATE_INDEX,
    # CREATE INDEX заполняет новый индекс через внутренний REINDEX.
    sqlite3.SQLITE_REINDEX,
    sqlite3.SQLITE_CREATE_VIEW,
    sqlite3.SQLITE_ALTER_TABLE,
    sqlite3.SQLITE_DROP_TABLE,
    sqlite3.SQLITE_DROP_INDEX,
    sqlite3.SQLITE_DROP_VIEW,
    sqlite3.SQLITE_TRANSACTION,
    sqlite3.SQLITE_SAVEPOINT,
}
SANDBOX_MAX_PAGES = 8192  # около 32 МБ при странице 4 КБ


def _sandbox_authorizer(action, arg1, arg2, _db_name, _source):
    if action not in SANDBOX_ACTIONS:
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION:
        function_name = str(arg2 or arg1 or "").lower()
        if function_name in BLOCKED_FUNCTIONS:
            return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def _elapsed(started: float) -> int:
    return round((time.perf_counter() - started) * 1000)


def _sqlite_error_result(error: sqlite3.Error, started: float) -> QueryResult:
    message = str(error)
    if (
        getattr(error, "sqlite_errorcode", None) == sqlite3.SQLITE_INTERRUPT
        or message.strip().lower() == "interrupted"
    ):
        return QueryResult(
            status="timeout",
            error_message="Время выполнения запроса истекло.",
            duration_ms=_elapsed(started),
        )
    if getattr(error, "sqlite_errorcode", None) == sqlite3.SQLITE_FULL or message == "database or disk is full":
        return QueryResult(
            status="limit_exceeded",
            error_message="Скрипт создаёт слишком много данных: размер песочницы ограничен 32 МБ.",
            duration_ms=_elapsed(started),
        )
    if message in {"not authorized", "authorization denied"}:
        message = (
            "Команда запрещена в тренажёре: доступны SELECT, INSERT, UPDATE, "
            "DELETE, CREATE/ALTER/DROP TABLE, CREATE INDEX и CREATE VIEW."
        )
    return QueryResult(
        status="sql_error",
        error_message=message[:400],
        duration_ms=_elapsed(started),
    )


def _sandbox_copy(dataset: str | None = None) -> sqlite3.Connection:
    """Копия учебной базы в памяти: исходный файл открывается только на чтение."""
    source = connect_dataset(dataset)
    try:
        sandbox = sqlite3.connect(":memory:")
        source.backup(sandbox)
    finally:
        source.close()
    sandbox.execute("PRAGMA foreign_keys = ON")
    sandbox.execute(f"PRAGMA max_page_count = {SANDBOX_MAX_PAGES}")
    sandbox.execute("PRAGMA trusted_schema = OFF")
    sandbox.enable_load_extension(False)
    return sandbox


def run_script(
    sql: str,
    check_sql: str,
    row_limit: int | None = None,
    *,
    log_label: str | None = None,
    dataset: str | None = None,
) -> QueryResult:
    """Выполняет скрипт (INSERT, UPDATE, CREATE TABLE …) на временной копии
    базы и возвращает результат проверочного запроса check_sql — состояние
    данных после скрипта. Копия уничтожается сразу после проверки."""
    started = time.perf_counter()
    sql = sql.strip()
    if not sql:
        return QueryResult(status="rejected", error_message="Введите SQL-запрос.")
    if len(sql) > current_app.config["SQL_MAX_LENGTH"]:
        return QueryResult(
            status="rejected",
            error_message="Запрос превышает 20 000 символов.",
        )
    if not sqlite3.complete_statement(sql if sql.endswith(";") else sql + ";"):
        return QueryResult(
            status="sql_error",
            error_message="Скрипт не завершён: проверьте кавычки и скобки.",
        )

    connection = None
    try:
        connection = _sandbox_copy(dataset)
        if hasattr(connection, "setlimit"):
            connection.setlimit(
                sqlite3.SQLITE_LIMIT_LENGTH,
                current_app.config["SQL_VALUE_MAX_BYTES"],
            )
        connection.set_authorizer(_sandbox_authorizer)
        deadline = time.monotonic() + current_app.config["SQL_TIMEOUT_SECONDS"]
        connection.set_progress_handler(
            lambda: 1 if time.monotonic() > deadline else 0,
            1000,
        )
        changes_before = connection.total_changes
        try:
            connection.executescript(sql)
        except sqlite3.Error as error:
            return _sqlite_error_result(error, started)
        finally:
            if log_label:
                log_sql(log_label, sql, (), (time.perf_counter() - started) * 1000)
        changed_rows = connection.total_changes - changes_before

        # Проверочный запрос — серверный код, ему ограничения скрипта не нужны.
        connection.set_authorizer(None)
        check_deadline = time.monotonic() + current_app.config["SQL_TIMEOUT_SECONDS"]
        connection.set_progress_handler(
            lambda: 1 if time.monotonic() > check_deadline else 0,
            1000,
        )
        try:
            cursor = connection.execute(check_sql)
        except sqlite3.Error as error:
            return QueryResult(
                status="sql_error",
                error_message=(
                    "Скрипт выполнен, но проверка не смогла прочитать результат: "
                    f"{str(error)[:300]}"
                ),
                duration_ms=_elapsed(started),
                changed_rows=changed_rows,
            )
        result = _collect(cursor, row_limit, started)
        result.changed_rows = changed_rows
        return result
    except MemoryError:
        return QueryResult(
            status="limit_exceeded",
            error_message="Результат слишком велик для обработки. Ограничьте запрос.",
            duration_ms=_elapsed(started),
            result_overflow=True,
        )
    except OSError:
        return QueryResult(
            status="sql_error",
            error_message="Учебная база недоступна. Проверьте файлы в папке data/.",
            duration_ms=_elapsed(started),
        )
    except sqlite3.Error as error:
        return _sqlite_error_result(error, started)
    finally:
        if connection is not None:
            connection.close()


def _collect(cursor, row_limit, started) -> QueryResult:
    """Считывает строки результата с ограничениями по числу строк и объёму."""
    limit = min(
        row_limit or current_app.config["SQL_ROW_LIMIT"],
        current_app.config["SQL_ROW_LIMIT"],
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
    duration_ms = _elapsed(started)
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


def run_query(
    sql: str,
    row_limit: int | None = None,
    *,
    log_label: str | None = None,
    connect=None,
    dataset: str | None = None,
) -> QueryResult:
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
        connection = connect() if connect else connect_dataset(dataset)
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
        try:
            cursor.execute(sql)
        finally:
            if log_label:
                log_sql(log_label, sql, (), (time.perf_counter() - started) * 1000)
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
            error_message="Учебная база недоступна. Проверьте файлы в папке data/.",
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


def run_app_query(sql: str) -> QueryResult:
    """SQL-консоль администратора: только чтение служебной базы app.db."""
    return run_query(
        sql,
        current_app.config["SQL_ROW_LIMIT"],
        log_label="app.db · консоль, только чтение",
        connect=connect_app_readonly,
    )
