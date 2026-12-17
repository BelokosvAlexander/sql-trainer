"""SQL-запросы админ-панели: каталог заданий, темы, журнал."""

import sqlite3

from .db import get_app_db, transaction
from .models import QueryResult
from .sql_runner import run_query, run_script
from .tags import set_task_tags


class CatalogError(Exception):
    """Ошибка каталога, которую можно показать администратору."""


def get_dashboard_counts() -> dict:
    row = get_app_db().execute(
        """
        SELECT
            (SELECT COUNT(*) FROM topics)                        AS topics,
            (SELECT COUNT(*) FROM tasks WHERE is_active = 1)     AS active_tasks,
            (SELECT COUNT(*) FROM tasks WHERE is_active = 0)     AS archived_tasks,
            (SELECT COUNT(*) FROM tasks WHERE source = 'custom') AS custom_tasks,
            (SELECT COUNT(*) FROM users)                         AS users,
            (SELECT COUNT(*) FROM study_groups)                  AS groups,
            (SELECT COUNT(*) FROM attempts)                      AS attempts,
            (SELECT COUNT(*) FROM solved_tasks)                  AS solutions
        """
    ).fetchone()
    return dict(row)


def get_audit_log(limit: int = 100) -> list:
    return get_app_db().execute(
        """
        SELECT id, table_name, record_id, action, details, created_at
        FROM audit_log
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()


def get_topics() -> list:
    return get_app_db().execute(
        """
        SELECT p.id, p.slug, p.title, p.description, p.position, p.source,
               d.slug AS dataset_slug, d.title AS dataset_title,
               COUNT(t.id) AS task_count,
               SUM(CASE WHEN t.is_active = 1 THEN 1 ELSE 0 END) AS active_count
        FROM topics AS p
        JOIN datasets AS d ON d.id = p.dataset_id
        LEFT JOIN tasks AS t ON t.topic_id = p.id
        GROUP BY p.id
        ORDER BY d.position, p.position
        """
    ).fetchall()


def get_topic(topic_id):
    if topic_id is None:
        return None
    return get_app_db().execute(
        """
        SELECT p.id, p.slug, p.title, d.slug AS dataset_slug
        FROM topics AS p JOIN datasets AS d ON d.id = p.dataset_id
        WHERE p.id = ?
        """,
        (topic_id,),
    ).fetchone()


def get_all_tasks() -> list:
    return get_app_db().execute(
        """
        SELECT t.id, t.slug, t.title, t.difficulty, t.kind, t.is_active,
               t.source, p.title AS topic_title, p.position AS topic_position,
               d.title AS dataset_title, t.position,
               (SELECT COUNT(*) FROM attempts a WHERE a.task_id = t.id) AS attempt_count,
               (SELECT COUNT(*) FROM solved_tasks s WHERE s.task_id = t.id) AS solver_count
        FROM tasks AS t
        JOIN topics AS p ON p.id = t.topic_id
        JOIN datasets AS d ON d.id = p.dataset_id
        ORDER BY t.is_active DESC, d.position, p.position, t.position, t.id
        """
    ).fetchall()


def get_task_by_id(task_id: int):
    return get_app_db().execute(
        """
        SELECT t.*, p.title AS topic_title
        FROM tasks AS t JOIN topics AS p ON p.id = t.topic_id
        WHERE t.id = ?
        """,
        (task_id,),
    ).fetchone()


def verify_solution(form: dict) -> QueryResult:
    """Эталон выполняется на учебной базе до сохранения: сломанное задание
    не попадёт в каталог."""
    topic = get_topic(form.get("topic_id"))
    dataset = topic["dataset_slug"] if topic else None
    if form["kind"] == "modify":
        result = run_script(
            form["solution_sql"], form["check_sql"], 200, dataset=dataset
        )
    else:
        result = run_query(form["solution_sql"], 200, dataset=dataset)
    if result.status == "ok" and result.result_overflow:
        result.status = "limit_exceeded"
        result.error_message = "Эталон возвращает больше 200 строк."
    return result


def _next_custom_position(connection, table: str, topic_id: int | None = None) -> int:
    # Пользовательские записи нумеруются с 100, чтобы не конфликтовать
    # с позициями встроенного каталога при его обновлении.
    if table == "tasks":
        row = connection.execute(
            "SELECT MAX(COALESCE(MAX(position), 0), 99) + 1 FROM tasks WHERE topic_id = ?",
            (topic_id,),
        ).fetchone()
    else:
        row = connection.execute(
            "SELECT MAX(COALESCE(MAX(position), 0), 99) + 1 FROM topics"
        ).fetchone()
    return row[0]


def save_task(form: dict, task_id: int | None) -> int:
    """Создание или изменение задания вместе с тегами — одна транзакция."""
    connection = get_app_db()
    check_sql = form["check_sql"] if form["kind"] == "modify" else None
    try:
        with transaction(connection):
            if task_id is None:
                position = _next_custom_position(connection, "tasks", form["topic_id"])
                cursor = connection.execute(
                    """
                    INSERT INTO tasks (
                        topic_id, slug, title, prompt, hint, difficulty,
                        starter_sql, solution_sql, order_matters, row_limit,
                        position, is_active, source, kind, check_sql
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 200, ?, 1, 'custom', ?, ?)
                    """,
                    (
                        form["topic_id"], form["slug"], form["title"], form["prompt"],
                        form["hint"], form["difficulty"], form["starter_sql"],
                        form["solution_sql"], form["order_matters"], position,
                        form["kind"], check_sql,
                    ),
                )
                task_id = cursor.lastrowid
            else:
                current = connection.execute(
                    "SELECT topic_id, position FROM tasks WHERE id = ?", (task_id,)
                ).fetchone()
                position = current["position"]
                if current["topic_id"] != form["topic_id"]:
                    position = _next_custom_position(connection, "tasks", form["topic_id"])
                connection.execute(
                    """
                    UPDATE tasks
                    SET topic_id = ?, slug = ?, title = ?, prompt = ?, hint = ?,
                        difficulty = ?, starter_sql = ?, solution_sql = ?,
                        order_matters = ?, position = ?, kind = ?, check_sql = ?,
                        source = 'custom'
                    WHERE id = ?
                    """,
                    (
                        form["topic_id"], form["slug"], form["title"], form["prompt"],
                        form["hint"], form["difficulty"], form["starter_sql"],
                        form["solution_sql"], form["order_matters"], position,
                        form["kind"], check_sql, task_id,
                    ),
                )
            set_task_tags(connection, task_id, form["solution_sql"])
    except sqlite3.IntegrityError as error:
        if "tasks.slug" in str(error):
            raise CatalogError("Задание с таким адресом (slug) уже существует.") from error
        raise CatalogError(str(error)) from error
    return task_id


def toggle_task(task_id: int):
    connection = get_app_db()
    row = connection.execute(
        "SELECT title, is_active FROM tasks WHERE id = ?", (task_id,)
    ).fetchone()
    if row is None:
        return None, None
    connection.execute(
        "UPDATE tasks SET is_active = 1 - is_active, source = 'custom' WHERE id = ?",
        (task_id,),
    )
    connection.commit()
    return row["title"], 1 - row["is_active"]


def delete_task(task_id: int):
    connection = get_app_db()
    row = connection.execute("SELECT title FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        return None
    try:
        connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        connection.commit()
    except sqlite3.IntegrityError as error:
        connection.rollback()
        # Сообщение формирует триггер trg_tasks_protect_delete.
        raise CatalogError(str(error)) from error
    return row["title"]


def get_datasets() -> list:
    return get_app_db().execute(
        "SELECT id, slug, title, subtitle FROM datasets ORDER BY position"
    ).fetchall()


def create_topic(slug: str, title: str, description: str, dataset: str = "chinook") -> None:
    connection = get_app_db()
    try:
        with transaction(connection):
            position = _next_custom_position(connection, "topics")
            connection.execute(
                """
                INSERT INTO topics (dataset_id, slug, title, description, position, source)
                VALUES ((SELECT id FROM datasets WHERE slug = ?), ?, ?, ?, ?, 'custom')
                """,
                (dataset, slug, title, description, position),
            )
    except sqlite3.IntegrityError as error:
        raise CatalogError("Тема с таким адресом уже существует.") from error
