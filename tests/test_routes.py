import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from markupsafe import escape

from app import create_app
from app.db import get_app_db
from app.repositories import get_task


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHINOOK_DATABASE = PROJECT_ROOT / "data" / "chinook.db"
TASK_URL = "/tasks/customers-brazil"
SOLUTION_SQL = (
    "SELECT CustomerId, FirstName, LastName, City, Email\n"
    "FROM customers\n"
    "WHERE Country = 'Brazil'\n"
    "ORDER BY LastName ASC, FirstName ASC, CustomerId ASC;"
)
ALTERNATIVE_SOLUTION_SQL = """
WITH brazil_customers AS (
    SELECT *
    FROM customers
    WHERE Country = 'Brazil'
)
SELECT CustomerId, FirstName, LastName, City, Email
FROM brazil_customers
ORDER BY LastName, FirstName, CustomerId
"""


class RouteTests(unittest.TestCase):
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
        self.client = self.app.test_client()

    def get_csrf_token(self):
        response = self.client.get(TASK_URL)
        self.assertEqual(response.status_code, 200)
        with self.client.session_transaction() as session:
            return session["_csrf_token"]

    def post_sql(self, action, sql, csrf_token=None):
        if csrf_token is None:
            csrf_token = self.get_csrf_token()
        return self.client.post(
            f"{TASK_URL}/{action}",
            data={"sql": sql, "csrf_token": csrf_token},
        )

    def saved_attempts(self):
        with self.client.session_transaction() as session:
            client_id = session["client_id"]
        with self.app.app_context():
            rows = get_app_db().execute(
                """
                SELECT action, status, is_correct, sql_text
                FROM attempts
                WHERE client_id = ?
                ORDER BY id
                """,
                (client_id,),
            ).fetchall()
            return [tuple(row) for row in rows]

    def test_main_pages_render(self):
        pages = {
            "/": "SQL-тренажёр",
            "/topics/basics": "Основы SELECT",
            TASK_URL: "Клиенты из Бразилии",
            "/schema": "Схема базы данных",
            "/attempts": "История попыток",
        }

        for url, expected_text in pages.items():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertIn(expected_text, response.get_data(as_text=True))

    def test_run_post_with_csrf_executes_query(self):
        response = self.post_sql(
            "run", "SELECT CustomerId FROM customers WHERE CustomerId = 1"
        )

        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("status status--ok", html)
        self.assertIn("CustomerId", html)
        self.assertIn("SELECT CustomerId FROM customers WHERE CustomerId = 1", html)
        self.assertEqual(self.saved_attempts()[0][:3], ("run", "ok", None))

    def test_check_post_with_csrf_accepts_reference_solution(self):
        response = self.post_sql("check", SOLUTION_SQL)

        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("status status--correct", html)
        self.assertIn("Верно! Результат совпадает с эталоном.", html)
        self.assertEqual(
            self.saved_attempts()[0][:3], ("check", "correct", 1)
        )

    def test_check_accepts_alternative_correct_query(self):
        response = self.post_sql("check", ALTERNATIVE_SOLUTION_SQL)

        self.assertEqual(response.status_code, 200)
        self.assertIn("status status--correct", response.get_data(as_text=True))
        self.assertEqual(
            self.saved_attempts()[0][:3], ("check", "correct", 1)
        )

    def test_check_rejects_incorrect_query(self):
        response = self.post_sql(
            "check",
            "SELECT CustomerId, FirstName, LastName, City, Email FROM customers",
        )

        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("status status--incorrect", html)
        self.assertIn("Количество строк не совпадает", html)
        self.assertEqual(
            self.saved_attempts()[0][:3], ("check", "incorrect", 0)
        )

    def test_posts_require_csrf_token(self):
        for action in ("run", "check"):
            with self.subTest(action=action):
                self.get_csrf_token()
                response = self.client.post(
                    f"{TASK_URL}/{action}", data={"sql": "SELECT 1"}
                )
                self.assertEqual(response.status_code, 400)
        self.assertEqual(self.saved_attempts(), [])

    def test_solution_sql_does_not_leak_into_task_html(self):
        with self.app.app_context():
            solution_sql = get_task("customers-brazil")["solution_sql"]

        responses = [
            self.client.get(TASK_URL),
            self.post_sql("check", "SELECT CustomerId FROM customers"),
        ]
        for response in responses:
            html = response.get_data(as_text=True)
            self.assertNotIn(solution_sql, html)
            self.assertNotIn(str(escape(solution_sql)), html)

    def test_attempt_history_is_updated_after_run_and_check(self):
        empty_history = self.client.get("/attempts").get_data(as_text=True)
        self.assertIn("История пока пуста", empty_history)

        run_sql = "SELECT 987654321 AS history_marker"
        self.post_sql("run", run_sql)
        history_after_run = self.client.get("/attempts").get_data(as_text=True)
        self.assertIn("Выполнение запроса", history_after_run)
        self.assertIn("987654321", history_after_run)

        self.post_sql("check", SOLUTION_SQL)
        history_after_check = self.client.get("/attempts").get_data(as_text=True)
        self.assertIn("Проверка решения", history_after_check)
        self.assertIn("Принято", history_after_check)

        attempts = self.saved_attempts()
        self.assertEqual(len(attempts), 2)
        self.assertEqual([row[0] for row in attempts], ["run", "check"])
        self.assertEqual(attempts[0][3], run_sql)
        self.assertEqual(attempts[1][3], SOLUTION_SQL)


if __name__ == "__main__":
    unittest.main()
