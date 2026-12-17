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


def get_datasets(client_id: str) -> list:
    """Учебные базы с числом тем и заданий и прогрессом текущего клиента."""
    return get_app_db().execute(
        """
        SELECT d.*,
               (SELECT COUNT(*) FROM topics p WHERE p.dataset_id = d.id) AS topic_count,
               (SELECT COUNT(*) FROM tasks x JOIN topics p ON p.id = x.topic_id
                WHERE p.dataset_id = d.id AND x.is_active = 1) AS task_count,
               (SELECT COUNT(*) FROM solved_tasks s
                JOIN tasks x ON x.id = s.task_id
                JOIN topics p ON p.id = x.topic_id
                WHERE p.dataset_id = d.id AND x.is_active = 1
                  AND s.client_id = ?) AS solved_count
        FROM datasets AS d
        ORDER BY d.position
        """,
        (client_id,),
    ).fetchall()


def get_dataset_row(slug: str, client_id: str):
    for row in get_datasets(client_id):
        if row["slug"] == slug:
            return row
    return None


def get_topics(client_id: str, dataset: str | None = None) -> list:
    return get_app_db().execute(
        """
        SELECT t.*, d.slug AS dataset_slug, d.title AS dataset_title,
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
        JOIN datasets AS d ON d.id = t.dataset_id
        WHERE ? IS NULL OR d.slug = ?
        ORDER BY d.position, t.position
        """,
        (client_id, client_id, dataset, dataset),
    ).fetchall()


def get_topic(slug: str, client_id: str):
    return get_app_db().execute(
        """
        SELECT t.*, d.slug AS dataset_slug, d.title AS dataset_title,
               d.subtitle AS dataset_subtitle,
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
        JOIN datasets AS d ON d.id = t.dataset_id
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
        SELECT t.*, p.slug AS topic_slug, p.title AS topic_title, p.article_id,
               d.slug AS dataset_slug, d.title AS dataset_title,
               d.subtitle AS dataset_subtitle, d.file_name AS dataset_file
        FROM tasks AS t
        JOIN topics AS p ON p.id = t.topic_id
        JOIN datasets AS d ON d.id = p.dataset_id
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
          AND p.dataset_id = (SELECT q.dataset_id FROM tasks AS x
                              JOIN topics AS q ON q.id = x.topic_id
                              WHERE x.id = ?)
        ORDER BY p.position, t.position, t.id
        """,
        (task_id,),
    ).fetchall()
    index = next((i for i, row in enumerate(rows) if row["id"] == task_id), None)
    if index is None:
        return {"previous": None, "next": None}
    return {
        "previous": rows[index - 1] if index > 0 else None,
        "next": rows[index + 1] if index + 1 < len(rows) else None,
    }


# ---------------------------------------------------------------------------
# Каталог, теги и персональные подборки
# ---------------------------------------------------------------------------

CATALOG_STATUSES = {"all", "solved", "unsolved"}


def get_tags_with_counts() -> list:
    return get_app_db().execute(
        """
        SELECT g.slug, g.title, COUNT(t.id) AS task_count
        FROM tags AS g
        JOIN task_tags AS tt ON tt.tag_id = g.id
        JOIN tasks AS t ON t.id = tt.task_id AND t.is_active = 1
        GROUP BY g.id
        ORDER BY g.id
        """
    ).fetchall()


def get_task_tags(task_id: int) -> list:
    return get_app_db().execute(
        """
        SELECT g.slug, g.title
        FROM task_tags AS tt
        JOIN tags AS g ON g.id = tt.tag_id
        WHERE tt.task_id = ?
        ORDER BY g.id
        """,
        (task_id,),
    ).fetchall()


def search_tasks(client_id: str, *, query: str = "", topic: str = "",
                 tag: str = "", difficulty: int | None = None,
                 kind: str = "", status: str = "all", dataset: str = "") -> list:
    """Поиск по каталогу: условия WHERE добавляются только для заданных
    фильтров, значения всегда передаются параметрами."""
    conditions = ["t.is_active = 1"]
    parameters: list = [client_id]
    if query:
        conditions.append("(t.title LIKE ? ESCAPE '\\' OR t.prompt LIKE ? ESCAPE '\\')")
        pattern = "%" + query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        parameters.extend([pattern, pattern])
    if dataset:
        conditions.append("d.slug = ?")
        parameters.append(dataset)
    if topic:
        conditions.append("p.slug = ?")
        parameters.append(topic)
    if tag:
        conditions.append(
            "EXISTS (SELECT 1 FROM task_tags AS tt JOIN tags AS g ON g.id = tt.tag_id "
            "WHERE tt.task_id = t.id AND g.slug = ?)"
        )
        parameters.append(tag)
    if difficulty in (1, 2, 3):
        conditions.append("t.difficulty = ?")
        parameters.append(difficulty)
    if kind in ("query", "modify"):
        conditions.append("t.kind = ?")
        parameters.append(kind)
    if status == "solved":
        conditions.append("s.task_id IS NOT NULL")
    elif status == "unsolved":
        conditions.append("s.task_id IS NULL")
    return get_app_db().execute(
        f"""
        SELECT t.slug, t.title, t.difficulty, t.kind,
               p.slug AS topic_slug, p.title AS topic_title,
               d.slug AS dataset_slug, d.title AS dataset_title,
               s.task_id IS NOT NULL AS solved,
               (SELECT group_concat(g.title, ' · ')
                FROM task_tags AS tt JOIN tags AS g ON g.id = tt.tag_id
                WHERE tt.task_id = t.id) AS tag_titles
        FROM tasks AS t
        JOIN topics AS p ON p.id = t.topic_id
        JOIN datasets AS d ON d.id = p.dataset_id
        LEFT JOIN solved_tasks AS s ON s.task_id = t.id AND s.client_id = ?
        WHERE {' AND '.join(conditions)}
        ORDER BY d.position, p.position, t.position
        """,
        parameters,
    ).fetchall()


def get_next_unsolved(client_id: str, dataset: str | None = None):
    return get_app_db().execute(
        """
        SELECT t.slug, t.title, p.title AS topic_title, d.title AS dataset_title
        FROM tasks AS t
        JOIN topics AS p ON p.id = t.topic_id
        JOIN datasets AS d ON d.id = p.dataset_id
        WHERE t.is_active = 1
          AND (? IS NULL OR d.slug = ?)
          AND NOT EXISTS (SELECT 1 FROM solved_tasks AS s
                          WHERE s.task_id = t.id AND s.client_id = ?)
        ORDER BY d.position, p.position, t.position
        LIMIT 1
        """,
        (dataset, dataset, client_id),
    ).fetchone()


def get_solution_info(task_id: int, client_id: str):
    return get_app_db().execute(
        "SELECT attempts_to_solve, solved_at FROM solved_tasks "
        "WHERE task_id = ? AND client_id = ?",
        (task_id, client_id),
    ).fetchone()


def get_task_attempts(task_id: int, client_id: str, limit: int = 5) -> list:
    return get_app_db().execute(
        """
        SELECT id, action, status, is_correct, created_at, sql_text
        FROM attempts
        WHERE task_id = ? AND client_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (task_id, client_id, limit),
    ).fetchall()


def get_own_attempt_sql(attempt_id: int, task_id: int, client_id: str):
    row = get_app_db().execute(
        "SELECT sql_text FROM attempts WHERE id = ? AND task_id = ? AND client_id = ?",
        (attempt_id, task_id, client_id),
    ).fetchone()
    return row["sql_text"] if row else None


def get_recently_solved(client_id: str, limit: int = 10) -> list:
    return get_app_db().execute(
        """
        SELECT t.slug, t.title, t.is_active, t.difficulty, s.attempts_to_solve, s.solved_at
        FROM solved_tasks AS s
        JOIN tasks AS t ON t.id = s.task_id
        WHERE s.client_id = ?
        ORDER BY s.solved_at DESC
        LIMIT ?
        """,
        (client_id, limit),
    ).fetchall()
