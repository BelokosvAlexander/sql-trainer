import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock

from markupsafe import escape

from app import create_app
from app.db import get_app_db
from app.repositories import get_stats
from app.cinema_tasks import CINEMA_TASKS, CINEMA_TOPICS
from app.practice_tasks import PRACTICE_TASKS, PRACTICE_TOPICS
from app.seed import TOPICS, seed_database, task_difficulty


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHINOOK_DATABASE = PROJECT_ROOT / "data" / "chinook.db"
EXPECTED_TASKS = [
    ("customers-brazil", "basics", 1, 1),
    ("longest-tracks", "basics", 2, 1),
    ("invoices-2012", "basics", 3, 1),
    ("love-tracks", "basics", 4, 1),
    ("invoices-selected-countries", "basics", 5, 1),
    ("like-underscore", "basics", 6, 1),
    ("tracks-albums-artists", "joins", 1, 2),
    ("playlist-track-counts", "joins", 2, 2),
    ("employee-managers", "joins", 3, 2),
    ("loyal-customers", "joins", 4, 2),
    ("albums-with-premium-tracks", "joins", 5, 2),
    ("longer-than-average", "advanced", 1, 3),
    ("top-customers-cte", "advanced", 2, 3),
    ("top-tracks-per-genre", "advanced", 3, 3),
    ("monthly-running-revenue", "advanced", 4, 3),
    ("tracks-above-genre-average", "advanced", 5, 3),
    ("customer-contact-cards", "text-dates", 1, 2),
    ("email-parts", "text-dates", 2, 2),
    ("composer-display-names", "text-dates", 3, 2),
    ("march-2011-invoice-calendar", "text-dates", 4, 2),
    ("employee-tenure-2013", "text-dates", 5, 2),
    ("genre-sales-revenue", "sales", 1, 3),
    ("track-purchase-frequency", "sales", 2, 3),
    ("genre-sales-2010-with-zeros", "sales", 3, 3),
    ("above-average-years", "sales", 4, 3),
    ("support-agent-revenue", "sales", 5, 3),
    ("contacts-union-all", "set-subqueries", 1, 3),
    ("countries-full-outer-join", "set-subqueries", 2, 3),
    ("unsold-artists-not-exists", "set-subqueries", 3, 3),
    ("customers-above-country-average", "set-subqueries", 4, 3),
    ("genre-stats-derived-table", "set-subqueries", 5, 3),
    ("customer-short-names", "functions", 1, 2),
    ("phone-digits", "functions", 2, 2),
    ("invoice-rounding", "functions", 3, 2),
    ("tracks-page-three", "functions", 4, 2),
    ("track-length-categories", "functions", 5, 2),
    ("insert-genre", "modify", 1, 2),
    ("insert-many-playlists", "modify", 2, 2),
    ("create-reviews-table", "modify", 3, 2),
    ("alter-add-age", "modify", 4, 2),
    ("update-jazz-prices", "modify", 5, 2),
    ("delete-tv-show-links", "modify", 6, 2),
    ("insert-select-top-customers", "modify", 7, 2),
    # Вторая учебная база — Sakila
    ("sakila-long-pg13", "sakila-basics", 1, 1),
    ("sakila-cheap-expensive", "sakila-basics", 2, 1),
    ("sakila-actors-son", "sakila-basics", 3, 1),
    ("sakila-inactive-customers", "sakila-basics", 4, 1),
    ("sakila-films-per-category", "sakila-joins", 1, 2),
    ("sakila-busy-actors", "sakila-joins", 2, 2),
    ("sakila-customers-by-country", "sakila-joins", 3, 2),
    ("sakila-films-not-in-stock", "sakila-joins", 4, 2),
    ("sakila-action-above-average", "sakila-advanced", 1, 3),
    ("sakila-best-customer-per-store", "sakila-advanced", 2, 3),
    ("sakila-running-revenue", "sakila-advanced", 3, 3),
    ("sakila-rental-days", "sakila-text-dates", 1, 2),
    ("sakila-not-returned", "sakila-text-dates", 2, 2),
    ("sakila-pretty-names", "sakila-text-dates", 3, 2),
    ("sakila-revenue-by-category", "sakila-sales", 1, 3),
    ("sakila-staff-monthly", "sakila-sales", 2, 3),
    ("sakila-top-rented-films", "sakila-sales", 3, 3),
    ("sakila-davis-union", "sakila-set-subqueries", 1, 3),
    ("sakila-no-horror-actors", "sakila-set-subqueries", 2, 3),
    ("sakila-store-avg-check", "sakila-set-subqueries", 3, 3),
    ("sakila-length-groups", "sakila-functions", 1, 2),
    ("sakila-third-page", "sakila-functions", 2, 2),
    ("sakila-feature-count", "sakila-functions", 3, 2),
    ("sakila-insert-category", "sakila-modify", 1, 2),
    ("sakila-raise-classics", "sakila-modify", 2, 2),
    ("sakila-delete-idle-copies", "sakila-modify", 3, 2),
    ("sakila-vip-table", "sakila-modify", 4, 2),
]
# Новые темы (условия, окна, рекурсия, проектирование) и база «Кинотеатр»:
# метаданные берутся из модулей заданий, порядок — как в каталоге.
TOPIC_POSITION = {slug: position for slug, _title, _description, position in TOPICS}
EXPECTED_TASKS = sorted(
    EXPECTED_TASKS
    + [
        (task["slug"], task["topic"], task["position"], task_difficulty(task))
        for task in PRACTICE_TASKS + CINEMA_TASKS
    ],
    key=lambda item: (TOPIC_POSITION[item[1]], item[2]),
)
TASK_COUNT = len(EXPECTED_TASKS)
EXPECTED_TOPICS = [
    ("basics", "Основы SELECT"),
    ("joins", "Соединения и агрегация"),
    ("advanced", "Подзапросы и оконные функции"),
    ("text-dates", "Текст, даты и NULL"),
    ("sales", "Аналитика продаж"),
    ("set-subqueries", "Объединения и подзапросы"),
    ("functions", "Функции и пагинация"),
    ("modify", "Изменение данных (песочница)"),
    ("sakila-basics", "Основы SELECT"),
    ("sakila-joins", "Соединения и агрегация"),
    ("sakila-advanced", "Подзапросы и оконные функции"),
    ("sakila-text-dates", "Текст, даты и NULL"),
    ("sakila-sales", "Аналитика проката"),
    ("sakila-set-subqueries", "Объединения и подзапросы"),
    ("sakila-functions", "Функции и пагинация"),
    ("sakila-modify", "Изменение данных (песочница)"),
]

EXPECTED_TOPICS += [(slug, title) for slug, title, _d, _p in PRACTICE_TOPICS + CINEMA_TOPICS]

class AllTasksTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.environment = mock.patch.dict(os.environ, {"SECRET_KEY": "test-secret-key-0123456789abcdef0123456789abcdef"})
        self.environment.start()
        self.addCleanup(self.environment.stop)

        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret-key-0123456789abcdef0123456789abcdef",
                "DATABASE": str(
                    Path(self.temporary_directory.name) / "app.db"
                ),
                "CHINOOK_DATABASE": str(CHINOOK_DATABASE),
            }
        )

    def load_tasks(self):
        with self.app.app_context():
            rows = get_app_db().execute(
                """
                SELECT t.id, t.slug, t.position, t.difficulty, t.solution_sql,
                       topics.slug AS topic_slug
                FROM tasks AS t
                JOIN topics ON topics.id = t.topic_id
                ORDER BY topics.position, t.position
                """
            ).fetchall()
            return [dict(row) for row in rows]

    def get_csrf_token(self, client, slug):
        response = client.get(f"/tasks/{slug}")
        self.assertEqual(response.status_code, 200)
        with client.session_transaction() as session:
            return session["_csrf_token"]

    def post_solution(self, client, slug, solution_sql):
        csrf_token = self.get_csrf_token(client, slug)
        return client.post(
            f"/tasks/{slug}/check",
            data={"sql": solution_sql, "csrf_token": csrf_token},
        )

    def test_all_tasks_are_seeded_with_correct_metadata(self):
        tasks = self.load_tasks()
        actual = [
            (task["slug"], task["topic_slug"], task["position"], task["difficulty"])
            for task in tasks
        ]

        self.assertEqual(len(tasks), TASK_COUNT)
        self.assertEqual(actual, EXPECTED_TASKS)

    def test_every_task_page_starts_with_empty_editor_and_hides_solution(self):
        tasks = self.load_tasks()
        self.assertEqual(len(tasks), TASK_COUNT)
        client = self.app.test_client()

        for task in tasks:
            with self.subTest(slug=task["slug"]):
                response = client.get(f"/tasks/{task['slug']}")
                html = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 200)
                editor = re.search(
                    r"<textarea\b[^>]*>(.*?)</textarea>", html, re.DOTALL
                )
                self.assertIsNotNone(editor)
                self.assertEqual(editor.group(1), "")
                self.assertIn(
                    'placeholder="Напишите SQL-запрос самостоятельно"', html
                )
                self.assertNotIn(task["solution_sql"], html)
                self.assertNotIn(str(escape(task["solution_sql"])), html)

    def test_all_topic_pages_render_with_their_tasks(self):
        client = self.app.test_client()

        for slug, title in EXPECTED_TOPICS:
            with self.subTest(slug=slug):
                response = client.get(f"/topics/{slug}")
                html = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 200)
                self.assertIn(title, html)
                expected_count = sum(1 for task in EXPECTED_TASKS if task[1] == slug)
                self.assertIn(f"Заданий в теме: {expected_count}", html)

    def test_every_reference_solution_is_correct_and_progress_reaches_100_percent(self):
        tasks = self.load_tasks()
        self.assertEqual(len(tasks), TASK_COUNT)
        client = self.app.test_client()

        for task in tasks:
            with self.subTest(slug=task["slug"]):
                response = self.post_solution(
                    client, task["slug"], task["solution_sql"]
                )
                self.assertEqual(response.status_code, 200)
                self.assertIn(
                    "status status--correct", response.get_data(as_text=True)
                )

        with client.session_transaction() as session:
            client_id = session["client_id"]
        with self.app.app_context():
            stats = get_stats(client_id)
        self.assertEqual(
            stats,
            {"total_tasks": TASK_COUNT, "total_solved": TASK_COUNT, "total_attempts": TASK_COUNT},
        )

        index_html = client.get("/").get_data(as_text=True)
        self.assertIn(f"Решено {TASK_COUNT} из {TASK_COUNT} заданий", index_html)
        self.assertIn(f'max="{TASK_COUNT}" value="{TASK_COUNT}"', index_html)

    def test_attempt_history_is_isolated_between_two_clients(self):
        first_client = self.app.test_client()
        second_client = self.app.test_client()
        first_sql = "SELECT 111111111 AS first_client_marker"
        second_sql = "SELECT 222222222 AS second_client_marker"

        first_token = self.get_csrf_token(first_client, "customers-brazil")
        first_response = first_client.post(
            "/tasks/customers-brazil/run",
            data={"sql": first_sql, "csrf_token": first_token},
        )
        self.assertEqual(first_response.status_code, 200)

        second_empty_history = second_client.get("/attempts").get_data(as_text=True)
        self.assertIn("История пока пуста", second_empty_history)
        self.assertNotIn("111111111", second_empty_history)

        second_token = self.get_csrf_token(second_client, "longest-tracks")
        second_response = second_client.post(
            "/tasks/longest-tracks/run",
            data={"sql": second_sql, "csrf_token": second_token},
        )
        self.assertEqual(second_response.status_code, 200)

        first_history = first_client.get("/attempts").get_data(as_text=True)
        second_history = second_client.get("/attempts").get_data(as_text=True)
        self.assertIn("111111111", first_history)
        self.assertNotIn("222222222", first_history)
        self.assertIn("222222222", second_history)
        self.assertNotIn("111111111", second_history)

        with first_client.session_transaction() as session:
            first_client_id = session["client_id"]
        with second_client.session_transaction() as session:
            second_client_id = session["client_id"]
        self.assertNotEqual(first_client_id, second_client_id)

        with self.app.app_context():
            attempts = get_app_db().execute(
                "SELECT client_id, sql_text FROM attempts ORDER BY id"
            ).fetchall()
        self.assertEqual(len(attempts), 2)
        self.assertEqual(attempts[0]["client_id"], first_client_id)
        self.assertEqual(attempts[0]["sql_text"], first_sql)
        self.assertEqual(attempts[1]["client_id"], second_client_id)
        self.assertEqual(attempts[1]["sql_text"], second_sql)

    def test_repeated_seed_does_not_duplicate_tasks(self):
        with self.app.app_context():
            connection = get_app_db()
            before = connection.execute(
                "SELECT id, slug FROM tasks ORDER BY id"
            ).fetchall()

            seed_database(connection)
            connection.commit()

            after = connection.execute(
                "SELECT id, slug FROM tasks ORDER BY id"
            ).fetchall()
            task_count = connection.execute(
                "SELECT COUNT(*) FROM tasks"
            ).fetchone()[0]
            distinct_slugs = connection.execute(
                "SELECT COUNT(DISTINCT slug) FROM tasks"
            ).fetchone()[0]
            topic_count = connection.execute(
                "SELECT COUNT(*) FROM topics"
            ).fetchone()[0]

        self.assertEqual(len(before), TASK_COUNT)
        self.assertEqual([tuple(row) for row in after], [tuple(row) for row in before])
        self.assertEqual(task_count, TASK_COUNT)
        self.assertEqual(distinct_slugs, TASK_COUNT)
        self.assertEqual(topic_count, len(EXPECTED_TOPICS))


if __name__ == "__main__":
    unittest.main()
