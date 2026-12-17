"""Теория, обсуждение заданий и свободная SQL-консоль."""

import re

from app.seed import seed_database
from app.db import get_app_db
from app.sql_runner import run_query
from app.theory import render_article, runnable_examples
from app.theory_content import ARTICLES

from test_accounts_admin import AppTestCase


class TheoryTests(AppTestCase):
    def test_every_runnable_example_executes(self):
        with self.app.test_request_context():
            count = 0
            for article in ARTICLES:
                for dataset, sql in runnable_examples(article["body"]):
                    count += 1
                    with self.subTest(article=article["slug"], sql=sql[:40]):
                        result = run_query(sql, dataset=dataset)
                        self.assertEqual(result.status, "ok", result.error_message)
                        self.assertGreater(result.row_count, 0)
        self.assertGreaterEqual(count, 20)

    def test_index_and_article_pages(self):
        index = self.client.get("/theory").get_data(as_text=True)
        for article in ARTICLES:
            self.assertIn(f'href="/theory/{article["slug"]}"', index)
        page = self.client.get("/theory/joins-grouping").get_data(as_text=True)
        self.assertIn("Соединения таблиц и группировка", page)
        self.assertIn("Открыть в консоли", page)
        # Ссылки на практику в обеих базах.
        self.assertIn('href="/topics/joins"', page)
        self.assertIn('href="/topics/sakila-joins"', page)
        self.assertEqual(self.client.get("/theory/nothing").status_code, 404)

    def test_every_seed_topic_has_an_article(self):
        missing = self.query("SELECT slug FROM topics WHERE source = 'seed' AND article_id IS NULL")
        self.assertEqual([row[0] for row in missing], [])
        task_page = self.client.get("/tasks/sakila-davis-union").get_data(as_text=True)
        self.assertIn('href="/theory/union-exists"', task_page)

    def test_console_prefilled_from_article_example(self):
        html = self.client.get("/console?db=sakila&article=joins-grouping&example=2").get_data(as_text=True)
        examples = [sql for dataset, sql in runnable_examples(
            next(a for a in ARTICLES if a["slug"] == "joins-grouping")["body"])]
        self.assertIn("film_actor", examples[2])
        self.assertIn("JOIN film_actor AS fa", html)

    def test_markup_is_escaped(self):
        html = str(render_article("## <b>Заголовок</b>\n<script>alert(1)</script> `<i>`\n```sql\n<img src=x>\n```"))
        self.assertNotIn("<script>", html)
        self.assertNotIn("<img", html)
        self.assertNotIn("<b>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_admin_edit_survives_reseed_and_is_audited(self):
        self.make_staff()
        response = self.post(
            "/admin/articles/select-basics/edit",
            {"title": "Свой заголовок", "summary": "Кратко", "body": "## Раздел\nНовый текст статьи для проверки."},
        )
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            seed_database(get_app_db())
            get_app_db().commit()
        row = self.query("SELECT title, source FROM articles WHERE slug = 'select-basics'")[0]
        self.assertEqual(tuple(row), ("Свой заголовок", "custom"))
        audit = self.query("SELECT details FROM audit_log WHERE table_name = 'articles'")
        self.assertIn("Свой заголовок", audit[-1][0])
        self.assertIn("Новый текст статьи", self.client.get("/theory/select-basics").get_data(as_text=True))


class CommentTests(AppTestCase):
    TASK = "/tasks/customers-brazil"

    def comment(self, body, client=None, spoiler=False):
        data = {"body": body}
        if spoiler:
            data["spoiler"] = "1"
        return self.post(f"{self.TASK}/comments", data, client=client)

    def test_guest_cannot_comment(self):
        response = self.comment("Вопрос гостя")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])
        self.assertEqual(self.query("SELECT COUNT(*) FROM task_comments")[0][0], 0)
        self.assertIn("чтобы писать комментарии", self.client.get(self.TASK).get_data(as_text=True))

    def test_post_escape_and_auto_spoiler(self):
        self.register()
        self.comment("Почему важен <b>ORDER BY</b>?")
        self.comment("Мой вариант: select * from customers where Country = 'Brazil'")
        html = self.client.get(self.TASK).get_data(as_text=True)
        self.assertIn("Почему важен &lt;b&gt;ORDER BY&lt;/b&gt;?", html)
        self.assertIn("Комментарий с решением — показать", html)
        spoilers = self.query("SELECT is_spoiler FROM task_comments ORDER BY id")
        self.assertEqual([row[0] for row in spoilers], [0, 1])

    def test_rate_limit(self):
        self.register()
        for number in range(5):
            self.comment(f"Комментарий номер {number}")
        html = self.comment("Шестой", ).get_data(as_text=True)
        self.assertEqual(self.query("SELECT COUNT(*) FROM task_comments")[0][0], 5)
        follow = self.client.get(self.TASK).get_data(as_text=True)
        self.assertIn("Слишком много комментариев", follow)

    def test_only_author_deletes_and_admin_hides(self):
        author = self.app.test_client()
        other = self.app.test_client()
        self.register(email="a@example.com", client=author)
        self.register(email="b@example.com", name="Пётр Сидоров", client=other)
        self.comment("Текст автора", client=author)
        comment_id = self.query("SELECT id FROM task_comments")[0][0]

        forbidden = self.post(f"/comments/{comment_id}/delete", client=other)
        self.assertEqual(forbidden.status_code, 403)

        admin = self.make_staff()
        self.post(f"/admin/comments/{comment_id}/toggle", client=admin)
        self.assertNotIn("Текст автора", other.get(self.TASK).get_data(as_text=True))
        self.assertIn("Текст автора", admin.get(self.TASK).get_data(as_text=True))
        self.assertIn("Текст автора", admin.get("/admin/comments").get_data(as_text=True))

        self.post(f"/comments/{comment_id}/delete", client=author)
        self.assertEqual(self.query("SELECT COUNT(*) FROM task_comments")[0][0], 0)
        actions = [row[0] for row in self.query(
            "SELECT action FROM audit_log WHERE table_name = 'task_comments' ORDER BY id")]
        self.assertEqual(actions, ["update", "delete"])


class ConsoleTests(AppTestCase):
    def test_select_runs_on_chosen_database(self):
        html = self.post("/console", {"db": "sakila", "sql": "SELECT COUNT(*) AS films FROM film"}).get_data(as_text=True)
        self.assertIn("1000", html)
        self.assertIn("sakila.db · только чтение", html)
        chinook = self.post("/console", {"db": "chinook", "sql": "SELECT COUNT(*) AS n FROM film"}).get_data(as_text=True)
        self.assertIn("no such table: film", chinook)

    def test_console_is_read_only(self):
        html = self.post("/console", {"db": "chinook", "sql": "DELETE FROM genres"}).get_data(as_text=True)
        self.assertIn("query-message--error", html)
        with self.app.test_request_context():
            result = run_query("SELECT COUNT(*) FROM genres", dataset="chinook")
        self.assertEqual(result.rows[0][0], 25)

    def test_unknown_database_falls_back_and_examples_prefill(self):
        html = self.client.get("/console?db=oracle&example=0").get_data(as_text=True)
        self.assertEqual(re.findall(r'name="db" value="(\w+)"', html), ["chinook"])
        self.assertIn("FROM tracks", html)
