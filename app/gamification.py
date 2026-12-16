"""Опыт, уровни и серия дней SQL BOOTCAMP.

Всё считается SQL-запросами к служебной базе: опыт — представление
v_client_xp, серия — оконная функция ROW_NUMBER() по дням с верными
решениями (задача «gaps and islands»)."""

from .db import get_app_db


XP_PER_DIFFICULTY = 10
FIRST_TRY_BONUS = 5
# Дни считаются по московскому времени: сервер хранит время в UTC.
DAY_SHIFT = "+3 hours"

LEVELS = (
    (1, "Новобранец", 0),
    (2, "Кадет", 30),
    (3, "Стажёр", 80),
    (4, "Junior", 160),
    (5, "Junior+", 260),
    (6, "Middle", 380),
    (7, "Middle+", 520),
    (8, "Senior", 680),
    (9, "Lead", 860),
    (10, "Архитектор БД", 1050),
)

WEEKDAYS = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс")


def sync_levels(connection) -> None:
    """Справочник уровней пересоздаётся из кода: на него никто не ссылается."""
    connection.execute("DELETE FROM levels")
    connection.executemany(
        "INSERT INTO levels (level, title, min_xp) VALUES (?, ?, ?)", LEVELS
    )


def task_xp(difficulty: int, attempts_to_solve: int) -> int:
    return difficulty * XP_PER_DIFFICULTY + (FIRST_TRY_BONUS if attempts_to_solve == 1 else 0)


def get_player(client_id: str) -> dict:
    """Опыт, текущий и следующий уровень одним запросом."""
    row = get_app_db().execute(
        """
        WITH me AS (
            SELECT COALESCE((SELECT xp FROM v_client_xp WHERE client_id = ?), 0) AS xp
        )
        SELECT
            me.xp,
            cur.level, cur.title, cur.min_xp,
            nxt.level AS next_level, nxt.title AS next_title, nxt.min_xp AS next_min_xp
        FROM me
        JOIN levels AS cur
          ON cur.min_xp = (SELECT MAX(min_xp) FROM levels WHERE min_xp <= me.xp)
        LEFT JOIN levels AS nxt
          ON nxt.min_xp = (SELECT MIN(min_xp) FROM levels WHERE min_xp > me.xp)
        """,
        (client_id,),
    ).fetchone()
    if row is None:
        return {"xp": 0, "level": 1, "title": LEVELS[0][1], "min_xp": 0,
                "next_level": None, "next_title": None, "next_min_xp": None,
                "level_percent": 100}
    player = dict(row)
    if player["next_min_xp"] is None:
        player["level_percent"] = 100
    else:
        span = player["next_min_xp"] - player["min_xp"]
        player["level_percent"] = round((player["xp"] - player["min_xp"]) * 100 / span)
    return player


def get_streak(client_id: str) -> dict:
    """Текущая и лучшая серия дней подряд хотя бы с одним верным решением."""
    connection = get_app_db()
    row = connection.execute(
        """
        WITH days AS (
            SELECT DISTINCT date(created_at, :shift) AS day
            FROM attempts
            WHERE client_id = :client AND is_correct = 1
        ),
        islands AS (
            SELECT day,
                   julianday(day) - ROW_NUMBER() OVER (ORDER BY day) AS island
            FROM days
        ),
        runs AS (
            SELECT MIN(day) AS first_day, MAX(day) AS last_day, COUNT(*) AS length
            FROM islands
            GROUP BY island
        )
        SELECT
            COALESCE((SELECT length FROM runs
                      WHERE last_day >= date('now', :shift, '-1 day')
                      ORDER BY last_day DESC LIMIT 1), 0) AS current,
            COALESCE((SELECT MAX(length) FROM runs), 0) AS best,
            EXISTS (SELECT 1 FROM days WHERE day = date('now', :shift)) AS today_done,
            date('now', :shift) AS today
        """,
        {"client": client_id, "shift": DAY_SHIFT},
    ).fetchone()
    week_rows = connection.execute(
        """
        WITH RECURSIVE week(n, day) AS (
            SELECT 0, date('now', :shift, 'weekday 0', '-6 days')
            UNION ALL
            SELECT n + 1, date(day, '+1 day') FROM week WHERE n < 6
        )
        SELECT week.n, week.day,
               EXISTS (SELECT 1 FROM attempts
                       WHERE client_id = :client AND is_correct = 1
                         AND date(created_at, :shift) = week.day) AS active
        FROM week ORDER BY week.n
        """,
        {"client": client_id, "shift": DAY_SHIFT},
    ).fetchall()
    streak = dict(row)
    streak["today_done"] = bool(streak["today_done"])
    streak["week"] = [
        {"label": WEEKDAYS[r["n"]], "day": r["day"], "active": bool(r["active"]),
         "is_today": r["day"] == streak["today"], "future": r["day"] > streak["today"]}
        for r in week_rows
    ]
    return streak


def get_levels() -> list:
    return get_app_db().execute(
        "SELECT level, title, min_xp FROM levels ORDER BY level"
    ).fetchall()
