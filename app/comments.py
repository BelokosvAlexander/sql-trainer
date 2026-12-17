"""Обсуждение заданий: комментарии зарегистрированных пользователей."""

import re

from .db import get_app_db, transaction

MAX_LENGTH = 2000
RATE_LIMIT = 5            # не больше стольких комментариев …
RATE_WINDOW = "-10 minutes"  # … за это время

# Похоже на готовый запрос — такой комментарий прячется под спойлер.
_LOOKS_LIKE_SQL = re.compile(r"\bselect\b[\s\S]*\bfrom\b|\b(insert|update|delete)\b[\s\S]*\b(into|set|from)\b", re.I)


class CommentError(Exception):
    pass


def looks_like_solution(body: str) -> bool:
    return bool(_LOOKS_LIKE_SQL.search(body))


def get_comments(task_id: int, *, include_hidden: bool = False) -> list:
    return get_app_db().execute(
        """
        SELECT c.id, c.body, c.is_spoiler, c.is_hidden, c.created_at, c.user_id,
               u.display_name AS author, u.role AS author_role,
               EXISTS (SELECT 1 FROM solved_tasks AS s
                       WHERE s.task_id = c.task_id AND s.client_id = u.client_id) AS author_solved
        FROM task_comments AS c
        JOIN users AS u ON u.id = c.user_id
        WHERE c.task_id = ? AND (? OR c.is_hidden = 0)
        ORDER BY c.created_at, c.id
        """,
        (task_id, int(include_hidden)),
    ).fetchall()


def add_comment(task_id: int, user_id: int, body: str, spoiler: bool) -> int:
    body = body.strip().replace("\r\n", "\n")
    if not 2 <= len(body) <= MAX_LENGTH:
        raise CommentError(f"Комментарий должен содержать от 2 до {MAX_LENGTH} символов.")
    connection = get_app_db()
    with transaction(connection):
        recent = connection.execute(
            "SELECT COUNT(*) FROM task_comments "
            "WHERE user_id = ? AND created_at >= strftime('%Y-%m-%dT%H:%M:%fZ', 'now', ?)",
            (user_id, RATE_WINDOW),
        ).fetchone()[0]
        if recent >= RATE_LIMIT:
            raise CommentError("Слишком много комментариев подряд. Попробуйте через несколько минут.")
        cursor = connection.execute(
            "INSERT INTO task_comments (task_id, user_id, body, is_spoiler) VALUES (?, ?, ?, ?)",
            (task_id, user_id, body, int(spoiler or looks_like_solution(body))),
        )
        return cursor.lastrowid


def get_comment(comment_id: int):
    return get_app_db().execute(
        """
        SELECT c.*, t.slug AS task_slug
        FROM task_comments AS c JOIN tasks AS t ON t.id = c.task_id
        WHERE c.id = ?
        """,
        (comment_id,),
    ).fetchone()


def delete_comment(comment_id: int) -> None:
    connection = get_app_db()
    with transaction(connection):
        connection.execute("DELETE FROM task_comments WHERE id = ?", (comment_id,))


def set_hidden(comment_id: int, hidden: bool) -> None:
    connection = get_app_db()
    with transaction(connection):
        connection.execute(
            "UPDATE task_comments SET is_hidden = ? WHERE id = ?",
            (int(hidden), comment_id),
        )


def get_recent_comments(limit: int = 100) -> list:
    """Лента для модерации в админ-панели."""
    return get_app_db().execute(
        """
        SELECT c.id, c.body, c.is_spoiler, c.is_hidden, c.created_at,
               u.display_name AS author, u.email AS author_email,
               t.slug AS task_slug, t.title AS task_title
        FROM task_comments AS c
        JOIN users AS u ON u.id = c.user_id
        JOIN tasks AS t ON t.id = c.task_id
        ORDER BY c.created_at DESC, c.id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
