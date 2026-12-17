"""Раздел «Теория»: разбор простой разметки статей и запросы к таблице articles.

Разметка намеренно минимальная (см. app/theory_content.py). Весь текст
экранируется, поэтому статья, отредактированная в админ-панели, не может
внедрить HTML или скрипт в страницу.
"""

import re

from markupsafe import Markup, escape

from .datasets import DATASETS
from .db import get_app_db, transaction
from .theory_content import ARTICLES

_INLINE_CODE = re.compile(r"`([^`]+)`")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_FENCE = re.compile(r"^```\s*(\w+)?\s*(\w+)?\s*$")


def _inline(text: str) -> str:
    html = str(escape(text))
    html = _INLINE_CODE.sub(r"<code>\1</code>", html)
    return _BOLD.sub(r"<strong>\1</strong>", html)


def parse_article(body: str) -> list[dict]:
    """Разбивает тело статьи на блоки: heading, paragraph, list, tip, code."""
    blocks: list[dict] = []
    lines = body.strip("\n").split("\n")
    index = 0
    while index < len(lines):
        line = lines[index].rstrip()
        fence = _FENCE.match(line)
        if fence:
            dataset = fence.group(2) if fence.group(2) in DATASETS else None
            code_lines = []
            index += 1
            while index < len(lines) and not lines[index].startswith("```"):
                code_lines.append(lines[index])
                index += 1
            blocks.append({"type": "code", "code": "\n".join(code_lines).strip("\n"),
                           "dataset": dataset})
        elif line.startswith("## "):
            blocks.append({"type": "heading", "text": line[3:].strip()})
        elif line.startswith("- "):
            if blocks and blocks[-1]["type"] == "list":
                blocks[-1]["items"].append(line[2:].strip())
            else:
                blocks.append({"type": "list", "items": [line[2:].strip()]})
        elif line.startswith("> "):
            blocks.append({"type": "tip", "text": line[2:].strip()})
        elif line.strip():
            blocks.append({"type": "paragraph", "text": line.strip()})
        index += 1
    return blocks


def render_article(body: str, example_url=None) -> Markup:
    """HTML статьи. example_url(dataset, number) — ссылка «Открыть в консоли»."""
    parts = []
    example_number = 0
    for block in parse_article(body):
        kind = block["type"]
        if kind == "heading":
            anchor = re.sub(r"[^\w]+", "-", block["text"].lower()).strip("-")
            parts.append(f'<h2 id="{escape(anchor)}">{_inline(block["text"])}</h2>')
        elif kind == "paragraph":
            parts.append(f"<p>{_inline(block['text'])}</p>")
        elif kind == "tip":
            parts.append(f'<aside class="theory-tip"><p>{_inline(block["text"])}</p></aside>')
        elif kind == "list":
            items = "".join(f"<li>{_inline(item)}</li>" for item in block["items"])
            parts.append(f"<ul>{items}</ul>")
        elif kind == "code":
            label = ""
            link = ""
            if block["dataset"]:
                dataset = DATASETS[block["dataset"]]
                label = f'<span class="theory-code__db">{escape(dataset.file_name)}</span>'
                if example_url is not None:
                    url = example_url(block["dataset"], example_number)
                    link = (f'<a class="theory-code__run" href="{escape(url)}">'
                            "Открыть в консоли →</a>")
                example_number += 1
            head = f'<div class="theory-code__bar">{label}{link}</div>' if label else ""
            parts.append(
                f'<figure class="theory-code">{head}'
                f'<pre class="sql-snippet" tabindex="0"><code>{escape(block["code"])}</code></pre>'
                "</figure>"
            )
    return Markup("\n".join(parts))


def runnable_examples(body: str) -> list[tuple[str, str]]:
    """Примеры, привязанные к учебной базе: (dataset, sql)."""
    return [
        (block["dataset"], block["code"])
        for block in parse_article(body)
        if block["type"] == "code" and block["dataset"]
    ]


# ---------------------------------------------------------------------------
# Служебная база
# ---------------------------------------------------------------------------

def sync_articles(connection) -> None:
    """Встроенные статьи обновляются из кода; правленные в админке — нет."""
    # Позиции освобождаем заранее, чтобы перестановка не упёрлась в UNIQUE.
    # Изменение position не трогает дату правки: триггер следит за текстом.
    connection.execute(
        "UPDATE articles SET position = -1000 - id WHERE source = 'seed'"
    )
    for position, article in enumerate(ARTICLES, start=1):
        connection.execute(
            """
            INSERT INTO articles (slug, title, summary, body, position, source)
            VALUES (?, ?, ?, ?, ?, 'seed')
            ON CONFLICT(slug) DO UPDATE SET
                title = excluded.title,
                summary = excluded.summary,
                body = excluded.body
            WHERE articles.source = 'seed'
              AND (articles.title IS NOT excluded.title
                   OR articles.summary IS NOT excluded.summary
                   OR articles.body IS NOT excluded.body)
            """,
            (article["slug"], article["title"], article["summary"],
             article["body"].strip("\n"), position),
        )
        connection.execute(
            "UPDATE articles SET position = ? WHERE slug = ? AND source = 'seed'",
            (position, article["slug"]),
        )
    # Встроенные статьи, удалённые из кода, уходят в конец списка.
    connection.execute(
        "UPDATE articles SET position = 1000 + id WHERE position < 0"
    )
    for article in ARTICLES:
        for topic in article["topics"]:
            slugs = [topic] + [f"{dataset}-{topic}" for dataset in DATASETS]
            placeholders = ",".join("?" for _ in slugs)
            connection.execute(
                f"""
                UPDATE topics
                SET article_id = (SELECT id FROM articles WHERE slug = ?)
                WHERE source = 'seed' AND slug IN ({placeholders})
                """,
                (article["slug"], *slugs),
            )


def get_articles() -> list:
    return get_app_db().execute(
        """
        SELECT a.slug, a.title, a.summary, a.position, a.updated_at, a.source,
               (SELECT COUNT(*) FROM topics AS p
                JOIN tasks AS t ON t.topic_id = p.id AND t.is_active = 1
                WHERE p.article_id = a.id) AS task_count
        FROM articles AS a
        ORDER BY a.position
        """
    ).fetchall()


def get_article(slug: str):
    return get_app_db().execute(
        "SELECT * FROM articles WHERE slug = ?", (slug,)
    ).fetchone()


def get_article_by_id(article_id: int):
    return get_app_db().execute(
        "SELECT * FROM articles WHERE id = ?", (article_id,)
    ).fetchone()


def get_article_topics(article_id: int, client_id: str) -> list:
    """Темы обеих баз, к которым относится статья, с прогрессом клиента."""
    return get_app_db().execute(
        """
        SELECT p.slug, p.title, d.title AS dataset_title, d.subtitle AS dataset_subtitle,
               COUNT(t.id) AS task_count,
               COUNT(s.task_id) AS solved_count
        FROM topics AS p
        JOIN datasets AS d ON d.id = p.dataset_id
        LEFT JOIN tasks AS t ON t.topic_id = p.id AND t.is_active = 1
        LEFT JOIN solved_tasks AS s ON s.task_id = t.id AND s.client_id = ?
        WHERE p.article_id = ?
        GROUP BY p.id
        ORDER BY d.position, p.position
        """,
        (client_id, article_id),
    ).fetchall()


def get_neighbours(position: int) -> dict:
    connection = get_app_db()
    previous = connection.execute(
        "SELECT slug, title FROM articles WHERE position < ? ORDER BY position DESC LIMIT 1",
        (position,),
    ).fetchone()
    following = connection.execute(
        "SELECT slug, title FROM articles WHERE position > ? ORDER BY position LIMIT 1",
        (position,),
    ).fetchone()
    return {"previous": previous, "next": following}


def update_article(article_id: int, title: str, summary: str, body: str) -> None:
    connection = get_app_db()
    with transaction(connection):
        connection.execute(
            """
            UPDATE articles
            SET title = ?, summary = ?, body = ?, source = 'custom'
            WHERE id = ?
            """,
            (title, summary, body, article_id),
        )
        connection.execute(
            "INSERT INTO audit_log (table_name, record_id, action, details) "
            "VALUES ('articles', ?, 'update', ?)",
            (article_id, f"Статья «{title}» отредактирована"),
        )
