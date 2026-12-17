"""Аналитические отчёты по служебной базе для администратора.

Каждый отчёт — обычный SQL-запрос с именованным параметром :group_id
(NULL — все группы). Текст запроса показывается под таблицей.
"""

from flask import Blueprint, render_template, request

from . import accounts
from .auth import role_required
from .db import get_app_db


bp = Blueprint("reports", __name__)


REPORTS = [
    {
        "slug": "rating",
        "title": "Рейтинг студентов",
        "description": "Оконная функция RANK() по числу решённых заданий; при равенстве выше тот, кто сделал меньше попыток.",
        "sql": """
SELECT RANK() OVER (ORDER BY solved_count DESC, attempt_count ASC) AS place,
       display_name AS student,
       COALESCE(group_name, '—') AS study_group,
       solved_count AS solved,
       attempt_count AS attempts
FROM v_user_progress
WHERE role = 'student'
  AND (:group_id IS NULL OR group_id = :group_id)
ORDER BY place, student
LIMIT 50""",
    },
    {
        "slug": "hardest",
        "title": "Самые сложные задания",
        "description": "Доля верных проверок среди всех проверок задания. Учитываются задания, которые проверяли хотя бы 3 раза (HAVING).",
        "sql": """
SELECT t.title AS task,
       COUNT(*) AS checks,
       SUM(a.is_correct) AS correct,
       ROUND(100.0 * SUM(a.is_correct) / COUNT(*), 1) AS success_percent
FROM attempts AS a
JOIN tasks AS t ON t.id = a.task_id
LEFT JOIN users AS u ON u.client_id = a.client_id
WHERE a.action = 'check' AND t.is_active = 1
  AND (:group_id IS NULL OR u.group_id = :group_id)
GROUP BY t.id
HAVING COUNT(*) >= 3
ORDER BY success_percent ASC, checks DESC
LIMIT 15""",
    },
    {
        "slug": "topics",
        "title": "Прогресс по темам",
        "description": "Коррелированные подзапросы: сколько решений получено в каждой теме и сколько разных студентов их получили.",
        "sql": """
SELECT d.title AS dataset,
       p.title AS topic,
       COUNT(t.id) AS tasks,
       (SELECT COUNT(*)
        FROM solved_tasks AS s
        JOIN tasks AS x ON x.id = s.task_id AND x.is_active = 1
        LEFT JOIN users AS u ON u.client_id = s.client_id
        WHERE x.topic_id = p.id
          AND (:group_id IS NULL OR u.group_id = :group_id)) AS solutions,
       (SELECT COUNT(DISTINCT u.id)
        FROM solved_tasks AS s
        JOIN tasks AS x ON x.id = s.task_id AND x.is_active = 1
        JOIN users AS u ON u.client_id = s.client_id
        WHERE x.topic_id = p.id
          AND (:group_id IS NULL OR u.group_id = :group_id)) AS students
FROM topics AS p
JOIN datasets AS d ON d.id = p.dataset_id
JOIN tasks AS t ON t.topic_id = p.id AND t.is_active = 1
GROUP BY p.id
ORDER BY d.position, p.position""",
    },
    {
        "slug": "datasets",
        "title": "Сравнение учебных баз",
        "description": "Цепочка LEFT JOIN datasets → topics → tasks → attempts: сколько заданий в каждой базе, сколько проверок и какая доля из них верная.",
        "sql": """
SELECT d.title AS dataset,
       d.subtitle AS subject,
       COUNT(DISTINCT t.id) AS tasks,
       COUNT(a.id) AS checks,
       COALESCE(SUM(a.is_correct), 0) AS correct,
       ROUND(100.0 * COALESCE(SUM(a.is_correct), 0) / NULLIF(COUNT(a.id), 0), 1)
           AS success_percent,
       COUNT(DISTINCT u.id) AS students
FROM datasets AS d
LEFT JOIN topics AS p ON p.dataset_id = d.id
LEFT JOIN tasks AS t ON t.topic_id = p.id AND t.is_active = 1
LEFT JOIN attempts AS a
       ON a.task_id = t.id AND a.action = 'check'
      AND (:group_id IS NULL OR a.client_id IN (
              SELECT client_id FROM users WHERE group_id = :group_id))
LEFT JOIN users AS u ON u.client_id = a.client_id
GROUP BY d.id
ORDER BY d.position""",
    },
    {
        "slug": "activity",
        "title": "Активность по дням",
        "description": "Число запусков и проверок за последние 30 дней: группировка по дате, извлечённой функцией date().",
        "sql": """
SELECT date(a.created_at) AS day,
       SUM(CASE WHEN a.action = 'run' THEN 1 ELSE 0 END) AS runs,
       SUM(CASE WHEN a.action = 'check' THEN 1 ELSE 0 END) AS checks,
       SUM(CASE WHEN a.is_correct = 1 THEN 1 ELSE 0 END) AS correct,
       COUNT(DISTINCT a.client_id) AS people
FROM attempts AS a
LEFT JOIN users AS u ON u.client_id = a.client_id
WHERE a.created_at >= strftime('%Y-%m-%dT%H:%M:%fZ', 'now', '-30 days')
  AND (:group_id IS NULL OR u.group_id = :group_id)
GROUP BY day
ORDER BY day DESC""",
    },
    {
        "slug": "errors",
        "title": "Частые ошибки SQL",
        "description": "Тексты ошибок SQLite, которые встречаются чаще всего: помогает понять, какие темы стоит повторить на паре.",
        "sql": """
SELECT a.error_message AS error,
       COUNT(*) AS times,
       COUNT(DISTINCT a.client_id) AS people,
       MAX(a.created_at) AS last_seen
FROM attempts AS a
LEFT JOIN users AS u ON u.client_id = a.client_id
WHERE a.status = 'sql_error'
  AND (:group_id IS NULL OR u.group_id = :group_id)
GROUP BY a.error_message
ORDER BY times DESC
LIMIT 15""",
    },
    {
        "slug": "unsolved",
        "title": "Задания, которые никто не решил",
        "description": "NOT EXISTS: активные задания без единой записи в solved_tasks у выбранной аудитории.",
        "sql": """
SELECT p.title AS topic, t.title AS task, t.difficulty
FROM tasks AS t
JOIN topics AS p ON p.id = t.topic_id
WHERE t.is_active = 1
  AND NOT EXISTS (
      SELECT 1 FROM solved_tasks AS s
      LEFT JOIN users AS u ON u.client_id = s.client_id
      WHERE s.task_id = t.id
        AND (:group_id IS NULL OR u.group_id = :group_id)
  )
ORDER BY p.position, t.position""",
    },
    {
        "slug": "attempts-to-solve",
        "title": "Попыток до первого верного решения",
        "description": "Среднее и максимальное число проверок до успеха. Данные заполняет триггер trg_attempts_record_solution.",
        "sql": """
SELECT t.title AS task,
       COUNT(*) AS solvers,
       ROUND(AVG(s.attempts_to_solve), 2) AS avg_attempts,
       MAX(s.attempts_to_solve) AS max_attempts
FROM solved_tasks AS s
JOIN tasks AS t ON t.id = s.task_id
LEFT JOIN users AS u ON u.client_id = s.client_id
WHERE t.is_active = 1
  AND (:group_id IS NULL OR u.group_id = :group_id)
GROUP BY t.id
ORDER BY avg_attempts DESC, solvers DESC
LIMIT 15""",
    },
    {
        "slug": "above-average",
        "title": "Студенты выше среднего",
        "description": "Скалярный подзапрос: студенты, решившие больше заданий, чем в среднем студенты той же выборки.",
        "sql": """
SELECT display_name AS student,
       COALESCE(group_name, '—') AS study_group,
       solved_count AS solved,
       ROUND(solved_count - (
           SELECT AVG(x.solved_count) FROM v_user_progress AS x
           WHERE x.role = 'student'
             AND (:group_id IS NULL OR x.group_id = :group_id)
       ), 1) AS above_average_by
FROM v_user_progress
WHERE role = 'student'
  AND (:group_id IS NULL OR group_id = :group_id)
  AND solved_count > (
      SELECT AVG(x.solved_count) FROM v_user_progress AS x
      WHERE x.role = 'student'
        AND (:group_id IS NULL OR x.group_id = :group_id)
  )
ORDER BY solved DESC, student""",
    },
    {
        "slug": "groups",
        "title": "Сводка по группам",
        "description": "Агрегаты по представлению v_user_progress в разрезе учебных групп.",
        "sql": """
SELECT g.name AS study_group,
       COUNT(v.user_id) AS students,
       COALESCE(SUM(v.solved_count), 0) AS solutions,
       ROUND(COALESCE(AVG(v.solved_count), 0), 1) AS avg_solved,
       COALESCE(SUM(v.attempt_count), 0) AS attempts
FROM study_groups AS g
LEFT JOIN v_user_progress AS v ON v.group_id = g.id AND v.role = 'student'
WHERE :group_id IS NULL OR g.id = :group_id
GROUP BY g.id
ORDER BY avg_solved DESC, study_group""",
    },
]


@bp.get("/reports")
@role_required("admin")
def reports():
    group_id = request.args.get("group", type=int)
    connection = get_app_db()
    results = []
    for report in REPORTS:
        cursor = connection.execute(report["sql"], {"group_id": group_id})
        results.append(
            {
                **report,
                "sql": report["sql"].strip(),
                "columns": [item[0] for item in cursor.description],
                "rows": cursor.fetchall(),
            }
        )
    return render_template(
        "reports.html",
        results=results,
        groups=accounts.get_groups(),
        group_id=group_id,
        noindex=True,
    )
