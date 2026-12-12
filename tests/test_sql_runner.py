import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from app import create_app
from app.sql_runner import run_query


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHINOOK_DATABASE = PROJECT_ROOT / "data" / "chinook.db"


class RunQueryTests(unittest.TestCase):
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
                "SQL_ROW_LIMIT": 200,
            }
        )
        self.app_context = self.app.app_context()
        self.app_context.push()
        self.addCleanup(self.app_context.pop)

    def test_select_returns_rows_from_real_chinook(self):
        result = run_query(
            "SELECT CustomerId, Country FROM customers WHERE CustomerId = 1"
        )

        self.assertEqual(result.status, "ok")
        self.assertEqual(result.columns, ["CustomerId", "Country"])
        self.assertEqual(result.rows, [(1, "Brazil")])
        self.assertEqual(result.row_count, 1)

    def test_cte_returns_rows_from_real_chinook(self):
        result = run_query(
            """
            WITH brazil_customers AS (
                SELECT CustomerId
                FROM customers
                WHERE Country = 'Brazil'
            )
            SELECT COUNT(*) AS customer_count
            FROM brazil_customers
            """
        )

        self.assertEqual(result.status, "ok")
        self.assertEqual(result.columns, ["customer_count"])
        self.assertEqual(result.rows, [(5,)])
        self.assertEqual(result.row_count, 1)

    def test_unsafe_and_multiple_statements_are_rejected(self):
        statements = {
            "DELETE": "DELETE FROM customers WHERE CustomerId = 1",
            "DROP": "DROP TABLE customers",
            "ATTACH": "ATTACH DATABASE 'other.db' AS other",
            "multiple statements": "SELECT 1; SELECT 2",
        }

        for label, sql in statements.items():
            with self.subTest(statement=label):
                result = run_query(sql)
                self.assertIn(result.status, {"rejected", "sql_error"})
                self.assertTrue(result.error_message)
                self.assertEqual(result.rows, [])

    def test_empty_result_preserves_columns(self):
        result = run_query(
            "SELECT CustomerId, Email FROM customers WHERE 1 = 0"
        )

        self.assertEqual(result.status, "ok")
        self.assertEqual(result.columns, ["CustomerId", "Email"])
        self.assertEqual(result.rows, [])
        self.assertEqual(result.row_count, 0)
        self.assertFalse(result.result_overflow)

    def test_result_over_200_rows_exceeds_limit(self):
        result = run_query("SELECT InvoiceId FROM invoices")

        self.assertEqual(result.status, "limit_exceeded")
        self.assertEqual(result.columns, ["InvoiceId"])
        self.assertEqual(result.row_count, 200)
        self.assertEqual(len(result.rows), 200)
        self.assertTrue(result.result_overflow)

    def test_long_recursive_cte_times_out(self):
        self.app.config["SQL_TIMEOUT_SECONDS"] = 0.05

        result = run_query(
            """
            WITH RECURSIVE counter(value) AS (
                SELECT 1
                UNION ALL
                SELECT value + 1
                FROM counter
                WHERE value < 1000000000
            )
            SELECT SUM(value) AS total
            FROM counter
            """
        )

        self.assertEqual(result.status, "timeout")
        self.assertIn("Время выполнения", result.error_message)


if __name__ == "__main__":
    unittest.main()
