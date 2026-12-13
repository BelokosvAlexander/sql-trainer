from .db import get_app_db


def get_sitemap_slugs() -> dict:
    connection = get_app_db()
    topics = connection.execute(
        "SELECT slug FROM topics ORDER BY position"
    ).fetchall()
    tasks = connection.execute(
        """
        SELECT t.slug
        FROM tasks AS t
        JOIN topics AS p ON p.id = t.topic_id
        WHERE t.is_active = 1
        ORDER BY p.position, t.position, t.id
        """
    ).fetchall()
    return {
        "topics": [row["slug"] for row in topics],
        "tasks": [row["slug"] for row in tasks],
    }


def get_topics(client_id: str) -> list:
    return get_app_db().execute(
        """
        SELECT t.*,
               (SELECT COUNT(*) FROM tasks x
                WHERE x.topic_id = t.id AND x.is_active = 1) AS task_count,
               (SELECT COUNT(DISTINCT a.task_id) FROM attempts a
                JOIN tasks x ON x.id = a.task_id
                WHERE x.topic_id = t.id AND x.is_active = 1 AND a.client_id = ?
                  AND a.is_correct = 1) AS solved_count,
               (SELECT COUNT(*) FROM attempts a
                JOIN tasks x ON x.id = a.task_id
                WHERE x.topic_id = t.id AND x.is_active = 1 AND a.client_id = ?) AS attempt_count
        FROM topics AS t
        ORDER BY t.position
        """,
        (client_id, client_id),
    ).fetchall()


def get_topic(slug: str, client_id: str):
    return get_app_db().execute(
        """
        SELECT t.*,
               (SELECT COUNT(*) FROM tasks x
                WHERE x.topic_id = t.id AND x.is_active = 1) AS task_count,
               (SELECT COUNT(DISTINCT a.task_id) FROM attempts a
                JOIN tasks x ON x.id = a.task_id
                WHERE x.topic_id = t.id AND x.is_active = 1 AND a.client_id = ?
                  AND a.is_correct = 1) AS solved_count,
               (SELECT COUNT(*) FROM attempts a
                JOIN tasks x ON x.id = a.task_id
                WHERE x.topic_id = t.id AND x.is_active = 1 AND a.client_id = ?) AS attempt_count
        FROM topics AS t
        WHERE t.slug = ?
        """,
        (client_id, client_id, slug),
    ).fetchone()


def get_tasks_for_topic(topic_id: int, client_id: str) -> list:
    return get_app_db().execute(
        """
        SELECT t.*,
               (SELECT a.status FROM attempts a
                WHERE a.task_id = t.id AND a.client_id = ?
                ORDER BY a.created_at DESC, a.id DESC LIMIT 1) AS last_status,
               EXISTS(SELECT 1 FROM attempts a
                      WHERE a.task_id = t.id AND a.client_id = ?
                        AND a.is_correct = 1) AS solved
        FROM tasks AS t
        WHERE t.topic_id = ? AND t.is_active = 1
        ORDER BY t.position
        """,
        (client_id, client_id, topic_id),
    ).fetchall()


def get_task(slug: str):
    return get_app_db().execute(
        """
        SELECT t.*, p.slug AS topic_slug, p.title AS topic_title
        FROM tasks AS t
        JOIN topics AS p ON p.id = t.topic_id
        WHERE t.slug = ? AND t.is_active = 1
        """,
        (slug,),
    ).fetchone()


def save_attempt(
    *,
    task_id: int,
    client_id: str,
    sql_text: str,
    action: str,
    status: str,
    is_correct: int | None,
    row_count: int | None,
    result_overflow: bool,
    error_message: str | None,
    duration_ms: int,
) -> None:
    connection = get_app_db()
    connection.execute(
        """
        INSERT INTO attempts (
            task_id, client_id, sql_text, action, status, is_correct,
            row_count, result_overflow, error_message, duration_ms
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            task_id,
            client_id,
            sql_text,
            action,
            status,
            is_correct,
            row_count,
            int(result_overflow),
            error_message,
            duration_ms,
        ),
    )
    connection.commit()


def get_attempts(client_id: str, limit: int = 50) -> list:
    return get_app_db().execute(
        """
        SELECT a.*, t.title AS task_title, t.slug AS task_slug,
               t.is_active AS task_is_active
        FROM attempts AS a
        JOIN tasks AS t ON t.id = a.task_id
        WHERE a.client_id = ?
        ORDER BY a.created_at DESC, a.id DESC
        LIMIT ?
        """,
        (client_id, limit),
    ).fetchall()


def get_stats(client_id: str) -> dict:
    row = get_app_db().execute(
        """
        SELECT
            (SELECT COUNT(*) FROM tasks WHERE is_active = 1) AS total_tasks,
            (SELECT COUNT(DISTINCT a.task_id) FROM attempts AS a
             JOIN tasks AS t ON t.id = a.task_id
             WHERE a.client_id = ? AND a.is_correct = 1 AND t.is_active = 1
            ) AS total_solved,
            (SELECT COUNT(*) FROM attempts WHERE client_id = ?) AS total_attempts
        """,
        (client_id, client_id),
    ).fetchone()
    return dict(row)


def get_task_neighbours(task_id: int) -> dict:
    connection = get_app_db()
    rows = connection.execute(
        """
        SELECT t.id, t.slug, t.title
        FROM tasks AS t
        JOIN topics AS p ON p.id = t.topic_id
        WHERE t.is_active = 1
        ORDER BY p.position, t.position, t.id
        """
    ).fetchall()
    index = next((i for i, row in enumerate(rows) if row["id"] == task_id), None)
    if index is None:
        return {"previous": None, "next": None}
    return {
        "previous": rows[index - 1] if index > 0 else None,
        "next": rows[index + 1] if index + 1 < len(rows) else None,
    }
