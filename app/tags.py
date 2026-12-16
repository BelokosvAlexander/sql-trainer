"""Автоматическая разметка заданий тегами по конструкциям эталонного SQL."""

import re


# (slug, название, регулярное выражение). Порядок задаёт порядок вывода.
TAG_RULES = [
    ("where", "WHERE", r"\bWHERE\b"),
    ("like", "LIKE и шаблоны", r"\b(LIKE|GLOB)\b"),
    ("order-limit", "ORDER BY и LIMIT", r"\bLIMIT\b"),
    ("pagination", "Пагинация OFFSET", r"\bOFFSET\b"),
    ("distinct", "DISTINCT", r"\bDISTINCT\b"),
    ("join", "JOIN", r"\bJOIN\b"),
    ("left-join", "LEFT JOIN", r"\bLEFT\s+(OUTER\s+)?JOIN\b"),
    ("aggregate", "Агрегатные функции", r"\b(COUNT|SUM|AVG|MIN|MAX|GROUP_CONCAT)\s*\("),
    ("group-by", "GROUP BY", r"\bGROUP\s+BY\b"),
    ("having", "HAVING", r"\bHAVING\b"),
    ("subquery", "Подзапросы", r"\(\s*SELECT\b"),
    ("exists", "EXISTS / NOT EXISTS", r"\bEXISTS\s*\("),
    ("cte", "CTE (WITH)", r"^\s*WITH\b"),
    ("recursive", "Рекурсивные CTE", r"\bWITH\s+RECURSIVE\b"),
    ("window", "Оконные функции", r"\bOVER\s*\("),
    ("case", "CASE", r"\bCASE\b"),
    ("set-ops", "UNION / INTERSECT / EXCEPT", r"\b(UNION|INTERSECT|EXCEPT)\b"),
    ("strings", "Строковые функции", r"\b(SUBSTR|INSTR|UPPER|LOWER|TRIM|REPLACE|LENGTH|PRINTF)\s*\(|\|\|"),
    ("dates", "Даты", r"\b(STRFTIME|JULIANDAY|DATE|DATETIME)\s*\("),
    ("null", "NULL", r"\bIS\s+(NOT\s+)?NULL\b|\b(COALESCE|IFNULL|NULLIF)\s*\("),
    ("numbers", "Числовые функции", r"\b(ROUND|CEIL|CEILING|FLOOR|ABS|MOD|POWER|SQRT|SIGN)\s*\("),
    ("insert", "INSERT", r"\bINSERT\b"),
    ("update", "UPDATE", r"^\s*UPDATE\b|;\s*UPDATE\b"),
    ("delete", "DELETE", r"\bDELETE\s+FROM\b"),
    ("ddl", "CREATE / ALTER TABLE", r"\b(CREATE|ALTER)\s+TABLE\b"),
]

_COMPILED = [
    (slug, title, re.compile(pattern, re.IGNORECASE | re.MULTILINE))
    for slug, title, pattern in TAG_RULES
]
_LITERALS = re.compile(r"'(?:[^']|'')*'|--[^\n]*|/\*.*?\*/", re.DOTALL)


def detect_tags(sql: str) -> list[str]:
    """Возвращает slug тегов для SQL; строковые литералы и комментарии
    не учитываются, чтобы 'GROUP BY' в тексте не считался конструкцией."""
    cleaned = _LITERALS.sub("''", sql or "")
    return [slug for slug, _title, regex in _COMPILED if regex.search(cleaned)]


def sync_tag_catalog(connection) -> None:
    for slug, title, _pattern in TAG_RULES:
        connection.execute(
            """
            INSERT INTO tags (slug, title) VALUES (?, ?)
            ON CONFLICT(slug) DO UPDATE SET title = excluded.title
            """,
            (slug, title),
        )


def set_task_tags(connection, task_id: int, solution_sql: str) -> None:
    connection.execute("DELETE FROM task_tags WHERE task_id = ?", (task_id,))
    for slug in detect_tags(solution_sql):
        connection.execute(
            """
            INSERT INTO task_tags (task_id, tag_id)
            SELECT ?, id FROM tags WHERE slug = ?
            """,
            (task_id, slug),
        )
