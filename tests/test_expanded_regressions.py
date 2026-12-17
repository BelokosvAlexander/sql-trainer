import os
from http.cookies import SimpleCookie
from html.parser import HTMLParser
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from app import _secret_key, create_app
from app.db import TASK_TABLES, get_app_db, get_schema_tables
from app.extra_tasks import NEW_TASKS
from app.sakila_tasks import SAKILA_TASKS
from app.more_tasks import MORE_TASKS
from app.practice_tasks import PRACTICE_TASKS
from app.cinema_tasks import CINEMA_TASKS
from app.seed import TASKS, TOPICS, seed_database, topic_dataset
from app.sql_runner import run_query, run_script


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHINOOK_DATABASE = PROJECT_ROOT / "data" / "chinook.db"
TEST_SECRET_KEY = "test-secret-key-0123456789abcdef0123456789abcdef"

EXPECTED_COLUMNS = {
    "customers-brazil": ["CustomerId", "FirstName", "LastName", "City", "Email"],
    "longest-tracks": ["TrackId", "TrackName", "DurationMinutes", "SizeMiB"],
    "invoices-2012": [
        "InvoiceId", "InvoiceDate", "BillingCity", "Total", "TotalWithMarkup",
    ],
    "love-tracks": ["TrackId", "TrackName", "Composer", "UnitPrice"],
    "tracks-albums-artists": [
        "TrackId", "TrackName", "AlbumTitle", "ArtistName", "UnitPrice",
    ],
    "playlist-track-counts": ["PlaylistId", "PlaylistName", "TrackCount"],
    "employee-managers": ["EmployeeId", "EmployeeName", "ManagerId", "ManagerName"],
    "loyal-customers": ["CustomerId", "CustomerName", "InvoiceCount", "TotalSpent"],
    "longer-than-average": ["TrackId", "TrackName", "Milliseconds"],
    "top-customers-cte": ["CustomerId", "CustomerName", "InvoiceCount", "TotalSpent"],
    "top-tracks-per-genre": [
        "GenreId", "GenreName", "TrackId", "TrackName", "Milliseconds", "DurationRank",
    ],
    "monthly-running-revenue": ["Month", "InvoiceCount", "Revenue", "RunningTotal"],
}
EXPECTED_COLUMNS.update(
    {task["slug"]: task["expected_columns"] for task in NEW_TASKS + MORE_TASKS + SAKILA_TASKS + PRACTICE_TASKS + CINEMA_TASKS}
)

EXPECTED_TASK_TABLES = {
    "customers-brazil": ["customers"],
    "longest-tracks": ["tracks"],
    "invoices-2012": ["invoices"],
    "love-tracks": ["tracks"],
    "tracks-albums-artists": ["tracks", "albums", "artists"],
    "playlist-track-counts": ["playlists", "playlist_track"],
    "employee-managers": ["employees"],
    "loyal-customers": ["customers", "invoices"],
    "longer-than-average": ["tracks"],
    "top-customers-cte": ["customers", "invoices"],
    "top-tracks-per-genre": ["tracks", "genres"],
    "monthly-running-revenue": ["invoices"],
}
EXPECTED_TASK_TABLES.update(
    {task["slug"]: task["tables"] for task in NEW_TASKS + MORE_TASKS + SAKILA_TASKS + PRACTICE_TASKS + CINEMA_TASKS}
)


class PageInspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements_by_id = {}
        self.links = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        element_id = attributes.get("id")
        if element_id:
            self.elements_by_id[element_id] = attributes
        if tag == "a":
            self.links.append(attributes)


class ExpandedRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.environment = mock.patch.dict(
            os.environ, {"SECRET_KEY": TEST_SECRET_KEY}
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)

        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": TEST_SECRET_KEY,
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

    def test_task_tables_and_expected_columns_cover_all_tasks(self):
        task_slugs = {task["slug"] for task in TASKS}
        self.assertEqual(len(TASKS), 145)
        self.assertEqual(len(SAKILA_TASKS), 27)
        self.assertEqual(len(NEW_TASKS), 13)
        self.assertEqual(TASK_TABLES, EXPECTED_TASK_TABLES)
        self.assertEqual(set(TASK_TABLES), task_slugs)
        self.assertEqual(set(EXPECTED_COLUMNS), task_slugs)

        with self.app.app_context():
            for task in TASKS:
                with self.subTest(slug=task["slug"]):
                    dataset = topic_dataset(task["topic"])
                    if task.get("kind") == "modify":
                        result = run_script(task["solution"], task["check"], dataset=dataset)
                    else:
                        result = run_query(task["solution"], dataset=dataset)
                    self.assertEqual(result.status, "ok", result.error_message)
                    self.assertFalse(result.result_overflow)
                    self.assertEqual(
                        result.columns, EXPECTED_COLUMNS[task["slug"]]
                    )
                    schema_tables = get_schema_tables(task["slug"], dataset)
                    self.assertEqual(
                        [table["name"] for table in schema_tables],
                        EXPECTED_TASK_TABLES[task["slug"]],
                    )

    def test_exactly_200_rows_pass_and_201_rows_exceed_limit(self):
        with self.app.app_context():
            for row_count in (200, 201):
                with self.subTest(row_count=row_count):
                    result = run_query(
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
                    self.assertEqual(result.row_count, 200)
                    self.assertEqual(len(result.rows), 200)
                    self.assertEqual(result.rows[-1], (200,))
                    if row_count == 200:
                        self.assertEqual(result.status, "ok")
                        self.assertFalse(result.result_overflow)
                    else:
                        self.assertEqual(result.status, "limit_exceeded")
                        self.assertTrue(result.result_overflow)

    def test_more_than_50_columns_does_not_show_empty_result_message(self):
        sql = "SELECT " + ", ".join(
            f"{number} AS column_{number}" for number in range(1, 52)
        )
        response = self.post_sql(sql)
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("status status--limit_exceeded", html)
        self.assertIn("Разрешено не больше 50 столбцов.", html)
        self.assertNotIn("Запрос не вернул строк.", html)

    def test_interrupt_in_identifier_does_not_misclassify_sql_error(self):
        with self.app.app_context():
            for sql in (
                "SELECT * FROM interrupt",
                "SELECT interrupted FROM customers",
            ):
                with self.subTest(sql=sql):
                    result = run_query(sql)
                    self.assertEqual(result.status, "sql_error")
                    self.assertNotEqual(result.status, "timeout")
                    self.assertTrue(result.error_message)

    def test_security_headers_are_present_on_200_and_404(self):
        expected_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        }
        for path, status in (("/", 200), ("/tasks/does-not-exist", 404)):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, status)
                for name, value in expected_headers.items():
                    self.assertEqual(response.headers.get(name), value)
                csp = response.headers.get("Content-Security-Policy", "")
                self.assertIn("default-src 'self'", csp)
                self.assertIn("script-src 'none'", csp)
                self.assertIn("frame-ancestors 'none'", csp)

    def test_xss_payload_is_escaped_in_value_column_and_history(self):
        value_payload = "<img src=x onerror=alert(1)>"
        column_payload = "<svg onload=alert(2)>"
        sql = f"SELECT '{value_payload}' AS \"{column_payload}\""

        response = self.post_sql(sql)
        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(value_payload, html)
        self.assertNotIn(column_payload, html)
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", html)
        self.assertIn("&lt;svg onload=alert(2)&gt;", html)

        history = self.client.get("/attempts").get_data(as_text=True)
        self.assertNotIn(value_payload, history)
        self.assertNotIn(column_payload, history)
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", history)
        self.assertIn("&lt;svg onload=alert(2)&gt;", history)

    def test_archived_task_in_history_has_no_task_link(self):
        response = self.post_sql("SELECT 1 AS archived_attempt")
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            connection = get_app_db()
            connection.execute(
                "UPDATE tasks SET is_active = 0 WHERE slug = 'customers-brazil'"
            )
            connection.commit()

        history_response = self.client.get("/attempts")
        history = history_response.get_data(as_text=True)
        self.assertEqual(history_response.status_code, 200)
        self.assertIn("Клиенты из Бразилии", history)
        self.assertIn("(архивное задание)", history)
        self.assertIn("archived_attempt", history)
        self.assertNotIn('href="/tasks/customers-brazil"', history)

    def test_seed_restores_reordered_positions_and_archives_removed_tasks(self):
        with self.app.app_context():
            connection = get_app_db()
            connection.execute("UPDATE topics SET position = 100000 + id")
            connection.execute("UPDATE tasks SET position = 100000 + id")
            basics_id = connection.execute(
                "SELECT id FROM topics WHERE slug = 'basics'"
            ).fetchone()[0]
            connection.execute(
                """
                INSERT INTO tasks (
                    topic_id, slug, title, prompt, hint, difficulty,
                    starter_sql, solution_sql, order_matters, row_limit,
                    position, is_active
                ) VALUES (?, 'removed-task', 'Удалённое', 'Удалённое', '', 1,
                          'SELECT 1', 'SELECT 1', 1, 200, 999999, 1)
                """,
                (basics_id,),
            )

            seed_database(connection)
            connection.commit()

            active_tasks = connection.execute(
                """
                SELECT t.slug, p.slug AS topic_slug, t.position
                FROM tasks AS t
                JOIN topics AS p ON p.id = t.topic_id
                WHERE t.is_active = 1
                ORDER BY p.position, t.position, t.id
                """
            ).fetchall()
            actual_tasks = [tuple(row) for row in active_tasks]
            topic_positions = {topic[0]: topic[3] for topic in TOPICS}
            expected_tasks = sorted(
                [
                    (task["slug"], task["topic"], task["position"])
                    for task in TASKS
                ],
                key=lambda task: (topic_positions[task[1]], task[2]),
            )
            removed = connection.execute(
                "SELECT is_active FROM tasks WHERE slug = 'removed-task'"
            ).fetchone()
            total_tasks = connection.execute(
                "SELECT COUNT(*) FROM tasks"
            ).fetchone()[0]
            topic_positions = connection.execute(
                "SELECT slug, position FROM topics ORDER BY position"
            ).fetchall()

        self.assertEqual(actual_tasks, expected_tasks)
        self.assertEqual(len(actual_tasks), 145)
        self.assertEqual(removed[0], 0)
        self.assertEqual(total_tasks, 146)
        self.assertEqual(
            [tuple(row) for row in topic_positions],
            sorted(((topic[0], topic[3]) for topic in TOPICS), key=lambda item: item[1]),
        )

    def test_secret_key_rejects_empty_and_short_files(self):
        for contents in ("", "short"):
            with self.subTest(length=len(contents)):
                with tempfile.TemporaryDirectory() as directory:
                    instance_path = Path(directory)
                    (instance_path / "secret_key").write_text(
                        contents, encoding="utf-8"
                    )
                    with mock.patch.dict(os.environ, {"SECRET_KEY": ""}):
                        with self.assertRaisesRegex(
                            RuntimeError, "слишком короткий ключ"
                        ):
                            _secret_key(instance_path)

    def test_secret_key_creation_uses_exclusive_file_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            instance_path = Path(directory)
            with mock.patch.dict(os.environ, {"SECRET_KEY": ""}):
                with mock.patch("app.os.open", wraps=os.open) as open_mock:
                    key = _secret_key(instance_path)

            flags = open_mock.call_args.args[1]
            self.assertTrue(flags & os.O_EXCL)
            self.assertTrue(flags & os.O_CREAT)
            self.assertGreaterEqual(len(key), 32)
            self.assertEqual(
                (instance_path / "secret_key").read_text(encoding="utf-8"), key
            )

    def test_submission_feedback_is_focusable_after_post(self):
        get_response = self.client.get("/tasks/customers-brazil")
        get_inspector = PageInspector()
        get_inspector.feed(get_response.get_data(as_text=True))
        self.assertNotIn("submission-feedback", get_inspector.elements_by_id)

        for action in ("run", "check"):
            with self.subTest(action=action):
                response = self.post_sql("SELECT 1 AS submitted_value", action=action)
                inspector = PageInspector()
                inspector.feed(response.get_data(as_text=True))
                attributes = inspector.elements_by_id.get("submission-feedback")
                self.assertEqual(response.status_code, 200)
                self.assertIsNotNone(attributes)
                self.assertEqual(attributes.get("tabindex"), "-1")
                self.assertIn("autofocus", attributes)

    def test_previous_and_next_task_navigation(self):
        cases = [
            ("customers-brazil", None, "longest-tracks"),
            ("longest-tracks", "customers-brazil", "invoices-2012"),
            (
                "tracks-above-genre-average",
                "monthly-running-revenue",
                "customer-contact-cards",
            ),
            ("support-agent-revenue", "above-average-years", "contacts-union-all"),
            ("insert-select-top-customers", "delete-tv-show-links", "invoice-size-labels"),
            ("design-playlist-upsert", "design-invoice-country-index", None),
            ("cinema-adult-films", None, "cinema-long-films"),
        ]
        for slug, previous, following in cases:
            with self.subTest(slug=slug):
                response = self.client.get(f"/tasks/{slug}")
                inspector = PageInspector()
                inspector.feed(response.get_data(as_text=True))
                for relation, expected in (("prev", previous), ("next", following)):
                    links = [
                        link.get("href")
                        for link in inspector.links
                        if relation in link.get("rel", "").split()
                    ]
                    expected_links = (
                        [] if expected is None else [f"/tasks/{expected}"]
                    )
                    self.assertEqual(links, expected_links)

    def test_session_cookie_is_persistent_and_has_security_attributes(self):
        response = self.client.get("/")
        cookie_header = response.headers.get("Set-Cookie", "")
        cookies = SimpleCookie()
        cookies.load(cookie_header)

        self.assertIn("session", cookies)
        session_cookie = cookies["session"]
        self.assertTrue(session_cookie["expires"])
        if session_cookie["max-age"]:
            self.assertGreater(int(session_cookie["max-age"]), 0)
        self.assertTrue(session_cookie["httponly"])
        self.assertEqual(session_cookie["samesite"], "Lax")
        self.assertEqual(session_cookie["path"], "/")
        with self.client.session_transaction() as session:
            self.assertTrue(session.permanent)


if __name__ == "__main__":
    unittest.main()
