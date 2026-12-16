"""SQL-запросы к учётным записям и учебным группам служебной базы."""

import secrets
import sqlite3

from flask import current_app

from .db import get_app_db, transaction


JOIN_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # без 0/O и 1/I
ROLES = ("student", "admin")
ROLE_TITLES = {
    "student": "Студент",
    "admin": "Администратор",
}


class AccountError(Exception):
    """Ошибка, которую можно показать пользователю."""


def new_join_code() -> str:
    return "".join(secrets.choice(JOIN_CODE_ALPHABET) for _ in range(8))


def get_user(user_id: int):
    return get_app_db().execute(
        """
        SELECT u.id, u.email, u.display_name, u.role, u.group_id,
               u.client_id, u.created_at, u.last_login_at,
               g.name AS group_name
        FROM users AS u
        LEFT JOIN study_groups AS g ON g.id = u.group_id
        WHERE u.id = ?
        """,
        (user_id,),
    ).fetchone()


def get_user_for_login(email: str):
    return get_app_db().execute(
        "SELECT id, password_hash, client_id FROM users WHERE email = ?",
        (email,),
    ).fetchone()


def find_group_by_code(code: str):
    return get_app_db().execute(
        "SELECT id, name, join_code FROM study_groups WHERE join_code = ?",
        (code.strip().upper(),),
    ).fetchone()


def is_listed_admin(email: str) -> bool:
    """Почта перечислена в переменной окружения ADMIN_EMAILS."""
    return email.strip().lower() in current_app.config.get("ADMIN_EMAILS", frozenset())


def create_user(
    *,
    email: str,
    display_name: str,
    password_hash: str,
    client_id: str,
    join_code: str = "",
) -> int:
    """Регистрация: проверка кода группы и вставка пользователя — одна транзакция.
    Анонимная история браузера остаётся за пользователем, потому что
    client_id учётной записи совпадает с client_id текущей сессии."""
    connection = get_app_db()
    with transaction(connection):
        group_id = None
        if join_code.strip():
            group = connection.execute(
                "SELECT id FROM study_groups WHERE join_code = ?",
                (join_code.strip().upper(),),
            ).fetchone()
            if group is None:
                raise AccountError("Группа с таким кодом не найдена.")
            group_id = group["id"]
        # Роль выбирается в самом INSERT: администратором становится почта
        # из ADMIN_EMAILS, а также первый пользователь, если администратора
        # в системе ещё нет. BEGIN IMMEDIATE исключает гонку двух регистраций.
        try:
            cursor = connection.execute(
                """
                INSERT INTO users (email, display_name, password_hash,
                                   role, group_id, client_id, last_login_at)
                VALUES (?, ?, ?,
                        CASE
                            WHEN ? THEN 'admin'
                            WHEN ? AND NOT EXISTS (
                                SELECT 1 FROM users WHERE role = 'admin'
                            ) THEN 'admin'
                            ELSE 'student'
                        END,
                        ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                """,
                (
                    email, display_name, password_hash,
                    int(is_listed_admin(email)),
                    int(bool(current_app.config.get("FIRST_USER_ADMIN", True))),
                    group_id, client_id,
                ),
            )
        except sqlite3.IntegrityError as error:
            if "users.email" in str(error):
                raise AccountError("Пользователь с такой почтой уже зарегистрирован.") from error
            raise
        return cursor.lastrowid


def sign_in(user_id: int, user_client_id: str, anonymous_client_id: str) -> None:
    """Вход: переносит анонимные попытки этого браузера в учётную запись.

    Всё выполняется одной транзакцией: если любой шаг упадёт, ROLLBACK
    вернёт историю в исходное состояние, и попытки не потеряются."""
    connection = get_app_db()
    with transaction(connection):
        if anonymous_client_id and anonymous_client_id != user_client_id:
            owned = connection.execute(
                "SELECT 1 FROM users WHERE client_id = ?",
                (anonymous_client_id,),
            ).fetchone()
            if owned is None:
                connection.execute(
                    "UPDATE attempts SET client_id = ? WHERE client_id = ?",
                    (user_client_id, anonymous_client_id),
                )
                # Если задание решено в обоих местах, остаётся более раннее
                # решение учётной записи, дубликат удаляется.
                connection.execute(
                    "UPDATE OR IGNORE solved_tasks SET client_id = ? "
                    "WHERE client_id = ?",
                    (user_client_id, anonymous_client_id),
                )
                connection.execute(
                    "DELETE FROM solved_tasks WHERE client_id = ?",
                    (anonymous_client_id,),
                )
        connection.execute(
            "UPDATE users SET last_login_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') "
            "WHERE id = ?",
            (user_id,),
        )
        # Почта, добавленная в ADMIN_EMAILS уже после регистрации,
        # получает права при следующем входе.
        connection.execute(
            "UPDATE users SET role = 'admin' "
            "WHERE id = ? AND role <> 'admin' AND ? = 1",
            (user_id, int(is_listed_admin(email_of(connection, user_id)))),
        )


def email_of(connection, user_id: int) -> str:
    row = connection.execute("SELECT email FROM users WHERE id = ?", (user_id,)).fetchone()
    return row["email"] if row else ""


def join_group(user_id: int, join_code: str) -> str:
    group = find_group_by_code(join_code)
    if group is None:
        raise AccountError("Группа с таким кодом не найдена.")
    connection = get_app_db()
    connection.execute(
        "UPDATE users SET group_id = ? WHERE id = ?", (group["id"], user_id)
    )
    connection.commit()
    return group["name"]


def change_password(user_id: int, password_hash: str) -> None:
    connection = get_app_db()
    connection.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id)
    )
    connection.commit()


def get_groups() -> list:
    return get_app_db().execute(
        """
        SELECT g.id, g.name, g.join_code, g.created_at,
               COUNT(u.id) AS member_count,
               creator.display_name AS created_by_name
        FROM study_groups AS g
        LEFT JOIN users AS u ON u.group_id = g.id
        LEFT JOIN users AS creator ON creator.id = g.created_by
        GROUP BY g.id
        ORDER BY g.name
        """
    ).fetchall()


def get_group(group_id: int):
    return get_app_db().execute(
        "SELECT id, name, join_code, created_at FROM study_groups WHERE id = ?",
        (group_id,),
    ).fetchone()


def create_group(name: str, created_by: int) -> str:
    connection = get_app_db()
    for _attempt in range(5):
        code = new_join_code()
        try:
            connection.execute(
                "INSERT INTO study_groups (name, join_code, created_by) "
                "VALUES (?, ?, ?)",
                (name, code, created_by),
            )
            connection.commit()
            return code
        except sqlite3.IntegrityError as error:
            connection.rollback()
            if "study_groups.name" in str(error):
                raise AccountError("Группа с таким названием уже существует.") from error
            if "join_code" not in str(error):
                raise AccountError("Название группы: от 2 до 80 символов.") from error
    raise AccountError("Не удалось сгенерировать код группы, повторите попытку.")


def get_group_members(group_id: int) -> list:
    return get_app_db().execute(
        """
        SELECT user_id, display_name, email, role, solved_count,
               attempt_count, last_activity_at
        FROM v_user_progress
        WHERE group_id = ?
        ORDER BY solved_count DESC, attempt_count ASC, display_name
        """,
        (group_id,),
    ).fetchall()


def get_users() -> list:
    return get_app_db().execute(
        """
        SELECT user_id, display_name, email, role, group_name,
               solved_count, attempt_count, last_activity_at
        FROM v_user_progress
        ORDER BY role DESC, display_name
        """
    ).fetchall()


def set_role(user_id: int, role: str) -> None:
    if role not in ROLES:
        raise AccountError("Неизвестная роль.")
    connection = get_app_db()
    try:
        connection.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))
        connection.commit()
    except sqlite3.IntegrityError as error:
        connection.rollback()
        # Сообщение формирует триггер trg_users_keep_last_admin.
        raise AccountError(str(error)) from error


def set_role_by_email(email: str, role: str) -> bool:
    connection = get_app_db()
    cursor = connection.execute(
        "UPDATE users SET role = ? WHERE email = ?", (role, email)
    )
    connection.commit()
    return cursor.rowcount == 1
