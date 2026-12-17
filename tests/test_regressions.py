import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest import mock

from app import create_app
from app.comparison import compare_results
from app.db import get_app_db
from app.models import QueryResult
from app.repositories import (
    get_stats,
    get_task,
    get_tasks_for_topic,
    get_topic,
    get_topics,
    save_attempt,
)
from app.sql_runner import run_query


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHINOOK_DATABASE = PROJECT_ROOT / "data" / "chinook.db"


def make_result(columns, rows):
    rows = [tuple(row) for row in rows]
    return QueryResult(
        columns=list(columns),
        rows=rows,
        row_count=len(rows),
    )


class RegressionTests(unittest.TestCase):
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

    def get_csrf_token(self, slug="customers-brazil"):
        response = self.client.get(f"/tasks/{slug}")
        self.assertEqual(response.status_code, 200)
        with self.client.session_transaction() as session:
            return session["_csrf_token"]

    def post_sql(self, sql, action="run", slug="customers-brazil"):
        return self.client.post(
            f"/tasks/{slug}/{action}",
            data={"sql": sql, "csrf_token": self.get_csrf_token(slug)},
        )

    def test_total_result_byte_limit_is_enforced(self):
        self.app.config["SQL_RESULT_MAX_BYTES"] = 24
        with self.app.app_context():
            result = run_query(
                """
                WITH RECURSIVE counter(value) AS (
                    SELECT 1
                    UNION ALL
                    SELECT value + 1
                    FROM counter
                    WHERE value < 10
                )
                SELECT value FROM counter
                """
            )

        self.assertEqual(result.status, "limit_exceeded")
        self.assertTrue(result.result_overflow)
        self.assertEqual(result.columns, ["value"])
        self.assertEqual(result.rows, [(1,), (2,), (3,)])
        self.assertEqual(result.row_count, 3)

    def test_non_ascii_invalid_and_empty_csrf_return_400(self):
        self.get_csrf_token()

        for token in ("токен-☃", "wrong-token", ""):
            with self.subTest(token=token):
                response = self.client.post(
                    "/tasks/customers-brazil/run",
                    data={"sql": "SELECT 1", "csrf_token": token},
                )
                self.assertEqual(response.status_code, 400)
                html = response.get_data(as_text=True)
                self.assertIn("Ошибка 400", html)
                self.assertIn("Некорректный запрос", html)

        with self.app.app_context():
            attempt_count = get_app_db().execute(
                "SELECT COUNT(*) FROM attempts"
            ).fetchone()[0]
        self.assertEqual(attempt_count, 0)

    def test_numbers_nulls_and_blobs_are_compared_by_value_and_type(self):
        for order_matters in (True, False):
            with self.subTest(order_matters=order_matters):
                actual = make_result(
                    ["number", "nullable", "payload"],
                    [(1.0, None, b"\x00\xff")],
                )
                expected = make_result(
                    ["number", "nullable", "payload"],
                    [(1, None, b"\x00\xff")],
                )
                self.assertTrue(
                    compare_results(actual, expected, order_matters).is_correct
                )

        unequal_values = [
            ((None,), (0,)),
            ((b"\x00",), (b"\x01",)),
            ((b"1",), ("1",)),
        ]
        for actual_row, expected_row in unequal_values:
            with self.subTest(actual=actual_row, expected=expected_row):
                actual = make_result(["value"], [actual_row])
                expected = make_result(["value"], [expected_row])
                self.assertFalse(
                    compare_results(actual, expected, False).is_correct
                )

    def test_unknown_slug_has_styled_404_and_large_body_has_styled_413(self):
        not_found = self.client.get("/tasks/does-not-exist")
        not_found_html = not_found.get_data(as_text=True)
        self.assertEqual(not_found.status_code, 404)
        self.assertIn("Ошибка 404", not_found_html)
        self.assertIn("Страница не найдена", not_found_html)

        too_large = self.client.post(
            "/tasks/customers-brazil/run",
            data={
                "sql": "x" * (64 * 1024 + 1),
                "csrf_token": self.get_csrf_token(),
            },
        )
        too_large_html = too_large.get_data(as_text=True)
        self.assertEqual(too_large.status_code, 413)
        self.assertIn("Ошибка 413", too_large_html)
        self.assertIn("Слишком большой запрос", too_large_html)

    def test_locked_attempt_database_does_not_hide_sql_result(self):
        sql = "SELECT 424242 AS visible_value"
        csrf_token = self.get_csrf_token()

        with mock.patch(
            "app.routes.repositories.save_attempt",
            side_effect=sqlite3.OperationalError("database is locked"),
        ) as save_attempt_mock, self.assertLogs(level="ERROR"):
            response = self.client.post(
                "/tasks/customers-brazil/run",
                data={"sql": sql, "csrf_token": csrf_token},
            )

        self.assertEqual(response.status_code, 200)
        save_attempt_mock.assert_called_once()
        html = response.get_data(as_text=True)
        self.assertIn("status status--ok", html)
        self.assertIn("visible_value", html)
        self.assertIn("424242", html)
        self.assertIn("Запрос обработан, но попытка не сохранена", html)
        self.assertIn("flash--warning", html)

    def test_deactivating_solved_task_keeps_global_and_topic_stats_consistent(self):
        client_id = "regression-client"
        with self.app.app_context():
            task = get_task("customers-brazil")
            save_attempt(
                task_id=task["id"],
                client_id=client_id,
                sql_text=task["solution_sql"],
                action="check",
                status="correct",
                is_correct=1,
                row_count=5,
                result_overflow=False,
                error_message=None,
                duration_ms=0,
            )
            before = get_stats(client_id)
            self.assertEqual(before["total_tasks"], 145)
            self.assertEqual(before["total_solved"], 1)

            connection = get_app_db()
            connection.execute(
                "UPDATE tasks SET is_active = 0 WHERE id = ?", (task["id"],)
            )
            connection.commit()

            after = get_stats(client_id)
            topic = dict(get_topic("basics", client_id))
            topic_from_list = dict(
                next(row for row in get_topics(client_id) if row["slug"] == "basics")
            )
            active_tasks = get_tasks_for_topic(topic["id"], client_id)

        self.assertEqual(after["total_tasks"], 144)
        self.assertEqual(after["total_solved"], 0)
        self.assertEqual(after["total_attempts"], 1)
        self.assertLessEqual(after["total_solved"], after["total_tasks"])
        self.assertEqual(topic["task_count"], 8)
        self.assertEqual(topic["solved_count"], 0)
        self.assertEqual(topic["attempt_count"], 0)
        self.assertEqual(
            (
                topic_from_list["task_count"],
                topic_from_list["solved_count"],
                topic_from_list["attempt_count"],
            ),
            (topic["task_count"], topic["solved_count"], topic["attempt_count"]),
        )
        self.assertEqual(len(active_tasks), 8)
        self.assertNotIn(
            "customers-brazil", {row["slug"] for row in active_tasks}
        )

    def test_results_from_51_to_200_rows_warn_about_first_50(self):
        for row_count in (51, 200):
            with self.subTest(row_count=row_count):
                response = self.post_sql(
                    f"""
                    WITH RECURSIVE counter(value) AS (
                        SELECT 1
                        UNION ALL
                        SELECT value + 1
                        FROM counter
                        WHERE value < {row_count}
                    )
                    SELECT value FROM counter
                    """
                )
                html = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 200)
                self.assertIn("status status--ok", html)
                self.assertIn(
                    f"Показаны первые 50 из {row_count} считанных строк.", html
                )
                self.assertIn("<td>50</td>", html)
                self.assertNotIn(f"<td>{row_count}</td>", html)


if __name__ == "__main__":
    unittest.main()
