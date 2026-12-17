import os
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app import create_app
from app.db import get_app_db
from app.repositories import get_task


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHINOOK_DATABASE = PROJECT_ROOT / "data" / "chinook.db"
SECRET = "test-secret-key-0123456789abcdef0123456789abcdef"
BRAZIL_SOLUTION = (
    "SELECT CustomerId, FirstName, LastName, City, Email FROM customers "
    "WHERE Country = 'Brazil' ORDER BY LastName, FirstName, CustomerId"
)

# Схема служебной базы до расширения: только три таблицы.
LEGACY_SCHEMA = """
CREATE TABLE topics (
    id INTEGER PRIMARY KEY, slug TEXT NOT NULL UNIQUE, title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '', position INTEGER NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY, topic_id INTEGER NOT NULL REFERENCES topics(id),
    slug TEXT NOT NULL UNIQUE, title TEXT NOT NULL, prompt TEXT NOT NULL,
    hint TEXT NOT NULL DEFAULT '', difficulty INTEGER NOT NULL,
    starter_sql TEXT NOT NULL DEFAULT '', solution_sql TEXT NOT NULL,
    order_matters INTEGER NOT NULL DEFAULT 0, row_limit INTEGER NOT NULL DEFAULT 200,
    position INTEGER NOT NULL, is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (topic_id, position)
);
CREATE TABLE attempts (
    id INTEGER PRIMARY KEY, task_id INTEGER NOT NULL REFERENCES tasks(id),
    client_id TEXT NOT NULL, sql_text TEXT NOT NULL, action TEXT NOT NULL,
    status TEXT NOT NULL, is_correct INTEGER, row_count INTEGER,
    result_overflow INTEGER NOT NULL DEFAULT 0, error_message TEXT,
    duration_ms INTEGER,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
INSERT INTO topics (id, slug, title, position) VALUES (1, 'basics', 'Старое', 1);
INSERT INTO tasks (id, topic_id, slug, title, prompt, difficulty, solution_sql, position)
VALUES (1, 1, 'customers-brazil', 'Старое', 'Старое', 1, 'SELECT 1', 1);
INSERT INTO attempts (task_id, client_id, sql_text, action, status, is_correct)
VALUES (1, 'legacy-client', 'SELECT 1', 'check', 'incorrect', 0),
       (1, 'legacy-client', 'SELECT 2', 'check', 'correct', 1);
"""


class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        environment = mock.patch.dict(os.environ, {"SECRET_KEY": SECRET})
        environment.start()
        self.addCleanup(environment.stop)
        self.database_path = Path(self.temporary_directory.name) / "app.db"
        self.app = self.make_app()
        self.client = self.app.test_client()

    def make_app(self):
        return create_app(
            {
                "TESTING": True,
                "SECRET_KEY": SECRET,
                "DATABASE": str(self.database_path),
                "CHINOOK_DATABASE": str(CHINOOK_DATABASE),
                "FIRST_USER_ADMIN": False,
                **self.extra_config,
            }
        )

    extra_config = {}

    def csrf(self, client=None):
        client = client or self.client
        client.get("/login")
        with client.session_transaction() as session:
            return session["_csrf_token"]

    def client_id(self, client=None):
        with (client or self.client).session_transaction() as session:
            return session["client_id"]

    def post(self, path, data=None, client=None, **kwargs):
        client = client or self.client
        payload = dict(data or {})
        payload["csrf_token"] = self.csrf(client)
        return client.post(path, data=payload, **kwargs)

    def register(self, email="student@example.com", name="Иван Петров",
                 password="password123", code="", client=None):
        return self.post(
            "/register",
            {
                "email": email,
                "display_name": name,
                "password": password,
                "password_confirm": password,
                "join_code": code,
            },
            client=client,
        )

    def login(self, email="student@example.com", password="password123", client=None):
        return self.post("/login", {"email": email, "password": password}, client=client)

    def logout(self, client=None):
        return self.post("/logout", client=client)

    def query(self, sql, parameters=()):
        with self.app.app_context():
            return get_app_db().execute(sql, parameters).fetchall()

    def execute(self, sql, parameters=()):
        with self.app.app_context():
            connection = get_app_db()
            connection.execute(sql, parameters)
            connection.commit()

    def make_staff(self, email="admin@example.com", role="admin", client=None):
        client = client or self.client
        self.register(email=email, name="Администратор", client=client)
        self.execute("UPDATE users SET role = ? WHERE email = ?", (role, email))
        return client

    def solve_brazil(self, client=None):
        return self.post("/tasks/customers-brazil/check", {"sql": BRAZIL_SOLUTION}, client=client)


class AccountTests(AppTestCase):
    def test_registration_keeps_anonymous_history_and_hashes_password(self):
        self.solve_brazil()
        anonymous_id = self.client_id()

        response = self.register()
        self.assertEqual(response.status_code, 302)

        user = self.query("SELECT * FROM users")[0]
        self.assertEqual(user["client_id"], anonymous_id)
        self.assertEqual(user["role"], "student")
        self.assertNotIn("password123", user["password_hash"])
        self.assertTrue(user["password_hash"].startswith(("scrypt:", "pbkdf2:")))
        index = self.client.get("/").get_data(as_text=True)
        self.assertIn("Иван Петров", index)
        self.assertIn('value="1"', index)

    def test_registration_validation_and_duplicate_email(self):
        bad = self.post("/register", {
            "email": "not-an-email", "display_name": "И",
            "password": "short", "password_confirm": "short",
        })
        self.assertEqual(bad.status_code, 400)
        html = bad.get_data(as_text=True)
        self.assertIn("корректный адрес", html)
        self.assertIn("от 2 до 60", html)
        self.assertIn("не меньше 8", html)

        self.register()
        self.logout()
        duplicate = self.register(email="STUDENT@example.com ")
        self.assertEqual(duplicate.status_code, 400)
        self.assertIn("уже зарегистрирован", duplicate.get_data(as_text=True))
        self.assertEqual(len(self.query("SELECT id FROM users")), 1)

    def test_unknown_group_code_rolls_back_registration(self):
        response = self.register(code="ZZZZZZZZ")
        self.assertEqual(response.status_code, 400)
        self.assertIn("не найдена", response.get_data(as_text=True))
        self.assertEqual(self.query("SELECT COUNT(*) FROM users")[0][0], 0)

    def test_login_merges_anonymous_attempts_in_one_transaction(self):
        self.register()
        user_client = self.client_id()
        self.logout()
        anonymous_client = self.client_id()
        self.assertNotEqual(anonymous_client, user_client)

        self.solve_brazil()
        self.assertEqual(
            self.query("SELECT COUNT(*) FROM solved_tasks WHERE client_id = ?",
                       (anonymous_client,))[0][0],
            1,
        )
        response = self.login()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client_id(), user_client)
        self.assertEqual(
            self.query("SELECT COUNT(*) FROM attempts WHERE client_id = ?",
                       (anonymous_client,))[0][0],
            0,
        )
        self.assertEqual(
            self.query("SELECT COUNT(*) FROM solved_tasks WHERE client_id = ?",
                       (user_client,))[0][0],
            1,
        )
        self.assertIsNotNone(self.query("SELECT last_login_at FROM users")[0][0])

    def test_wrong_password_and_unknown_email_get_same_message(self):
        self.register()
        self.logout()
        wrong = self.login(password="wrong-password")
        unknown = self.login(email="nobody@example.com")
        self.assertEqual(wrong.status_code, 400)
        self.assertEqual(unknown.status_code, 400)
        self.assertIn("Неверная почта или пароль", wrong.get_data(as_text=True))
        self.assertIn("Неверная почта или пароль", unknown.get_data(as_text=True))

    def test_login_redirect_rejects_external_next(self):
        self.register()
        self.logout()
        response = self.post("/login", {
            "email": "student@example.com", "password": "password123",
            "next": "//evil.example/steal",
        })
        self.assertEqual(response.headers["Location"], "/")

    def test_account_join_group_and_change_password(self):
        admin_client = self.app.test_client()
        self.make_staff(client=admin_client)
        self.post("/admin/groups", {"name": "НПИбд-01-25"}, client=admin_client)
        code = self.query("SELECT join_code FROM study_groups")[0][0]
        self.assertRegex(code, r"^[A-Z2-9]{8}$")

        self.register()
        self.post("/account", {"action": "join_group", "join_code": code.lower()})
        self.assertIn("НПИбд-01-25", self.client.get("/account").get_data(as_text=True))

        self.post("/account", {
            "action": "change_password", "current_password": "password123",
            "new_password": "new-password-1",
        })
        self.logout()
        self.assertEqual(self.login(password="new-password-1").status_code, 302)

    def test_account_requires_login(self):
        response = self.client.get("/account")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])


class AdminBootstrapTests(AppTestCase):
    extra_config = {"FIRST_USER_ADMIN": True, "ADMIN_EMAILS": frozenset({"boss@example.com"})}

    def test_first_user_becomes_admin_next_ones_are_students(self):
        first = self.register(email="first@example.com")
        self.assertEqual(first.status_code, 302)
        self.assertIn("права администратора", self.client.get("/").get_data(as_text=True))
        self.assertEqual(self.client.get("/admin/").status_code, 200)

        other = self.app.test_client()
        self.register(email="second@example.com", client=other)
        roles = dict(self.query("SELECT email, role FROM users"))
        self.assertEqual(roles, {"first@example.com": "admin", "second@example.com": "student"})
        self.assertEqual(other.get("/admin/").status_code, 403)

    def test_admin_emails_get_role_on_registration_and_login(self):
        self.register(email="first@example.com")
        self.logout()
        self.register(email="Boss@Example.com")
        self.assertEqual(self.query(
            "SELECT role FROM users WHERE email = 'boss@example.com'")[0][0], "admin")

        late = self.app.test_client()
        self.register(email="late@example.com", client=late)
        self.assertEqual(self.query(
            "SELECT role FROM users WHERE email = 'late@example.com'")[0][0], "student")
        self.app.config["ADMIN_EMAILS"] = frozenset({"late@example.com"})
        self.logout(client=late)
        self.login(email="late@example.com", client=late)
        self.assertEqual(self.query(
            "SELECT role FROM users WHERE email = 'late@example.com'")[0][0], "admin")

    def test_bootstrap_can_be_disabled(self):
        self.app.config["FIRST_USER_ADMIN"] = False
        self.register(email="first@example.com")
        self.assertEqual(self.query("SELECT role FROM users")[0][0], "student")


class AccessTests(AppTestCase):
    def test_students_and_guests_cannot_open_staff_pages(self):
        for path in ("/admin/", "/admin/tasks", "/reports", "/admin/console"):
            with self.subTest(path=path, who="guest"):
                self.assertEqual(self.client.get(path).status_code, 302)
        self.register()
        for path in ("/admin/", "/admin/tasks", "/reports", "/admin/users"):
            with self.subTest(path=path, who="student"):
                self.assertEqual(self.client.get(path).status_code, 403)

    def test_admin_sees_every_panel_page(self):
        self.make_staff()
        for path in ("/admin/", "/admin/tasks", "/admin/topics", "/admin/groups",
                     "/reports", "/admin/audit", "/admin/tasks/new",
                     "/admin/users", "/admin/console"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_only_student_and_admin_roles_exist(self):
        self.register()
        with self.assertRaises(sqlite3.IntegrityError):
            self.execute("UPDATE users SET role = 'teacher'")

    def test_cli_set_role(self):
        self.register()
        runner = self.app.test_cli_runner()
        result = runner.invoke(args=["set-role", "student@example.com", "admin"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(self.query("SELECT role FROM users")[0][0], "admin")
        missing = runner.invoke(args=["set-role", "nobody@example.com", "admin"])
        self.assertNotEqual(missing.exit_code, 0)


class AdminCatalogTests(AppTestCase):
    def task_form(self, **overrides):
        topic_id = self.query("SELECT id FROM topics WHERE slug = 'basics'")[0][0]
        form = {
            "topic_id": topic_id, "slug": "custom-genres", "title": "Все жанры",
            "prompt": "Выведите все жанры по алфавиту.", "hint": "",
            "difficulty": "1", "kind": "query", "starter_sql": "",
            "solution_sql": "SELECT GenreId, Name FROM genres ORDER BY Name",
            "check_sql": "", "order_matters": "1",
        }
        form.update(overrides)
        return form

    def test_create_task_verifies_solution_tags_it_and_logs_audit(self):
        self.make_staff()
        broken = self.post("/admin/tasks/new", self.task_form(solution_sql="SELECT nope FROM genres"))
        self.assertEqual(broken.status_code, 400)
        self.assertIn("не выполнилось", broken.get_data(as_text=True))
        self.assertEqual(self.query("SELECT COUNT(*) FROM tasks WHERE slug = 'custom-genres'")[0][0], 0)

        created = self.post("/admin/tasks/new", self.task_form())
        self.assertEqual(created.status_code, 302)
        task = self.query("SELECT * FROM tasks WHERE slug = 'custom-genres'")[0]
        self.assertEqual(task["source"], "custom")
        self.assertGreaterEqual(task["position"], 100)
        tags = {row[0] for row in self.query(
            "SELECT g.slug FROM task_tags tt JOIN tags g ON g.id = tt.tag_id WHERE tt.task_id = ?",
            (task["id"],),
        )}
        self.assertEqual(tags, set())
        self.assertTrue(self.query(
            "SELECT 1 FROM audit_log WHERE table_name = 'tasks' AND record_id = ? AND action = 'insert'",
            (task["id"],),
        ))
        page = self.client.get("/tasks/custom-genres")
        self.assertEqual(page.status_code, 200)

        # Перезапуск приложения не архивирует и не перезаписывает своё задание.
        self.make_app()
        self.assertEqual(self.query(
            "SELECT is_active FROM tasks WHERE slug = 'custom-genres'")[0][0], 1)

    def test_editing_seed_task_marks_it_custom_and_survives_reseed(self):
        self.make_staff()
        task_id = self.query("SELECT id FROM tasks WHERE slug = 'love-tracks'")[0][0]
        form = self.task_form(
            slug="love-tracks", title="Любовные треки (правка)",
            solution_sql="SELECT TrackId FROM tracks WHERE Name LIKE '%love%' ORDER BY TrackId",
        )
        self.assertEqual(self.post(f"/admin/tasks/{task_id}/edit", form).status_code, 302)
        self.make_app()
        row = self.query("SELECT title, source FROM tasks WHERE id = ?", (task_id,))[0]
        self.assertEqual(tuple(row), ("Любовные треки (правка)", "custom"))

    def test_delete_is_blocked_by_trigger_when_attempts_exist(self):
        self.solve_brazil()
        self.make_staff()
        task_id = self.query("SELECT id FROM tasks WHERE slug = 'customers-brazil'")[0][0]
        response = self.post(f"/admin/tasks/{task_id}/delete", follow_redirects=True)
        self.assertIn("удаление запрещено", response.get_data(as_text=True))
        self.assertEqual(self.query("SELECT COUNT(*) FROM tasks WHERE id = ?", (task_id,))[0][0], 1)

        self.post(f"/admin/tasks/{task_id}/toggle")
        self.assertEqual(self.query("SELECT is_active FROM tasks WHERE id = ?", (task_id,))[0][0], 0)
        self.assertTrue(self.query(
            "SELECT 1 FROM audit_log WHERE record_id = ? AND details LIKE '%архив%'", (task_id,)))

        self.post("/admin/tasks/new", self.task_form())
        new_id = self.query("SELECT id FROM tasks WHERE slug = 'custom-genres'")[0][0]
        self.post(f"/admin/tasks/{new_id}/delete")
        self.assertEqual(self.query("SELECT COUNT(*) FROM tasks WHERE id = ?", (new_id,))[0][0], 0)

    def test_modify_task_requires_check_sql_and_is_validated(self):
        self.make_staff()
        missing = self.post("/admin/tasks/new", self.task_form(
            slug="custom-insert", kind="modify",
            solution_sql="INSERT INTO genres (Name) VALUES ('Lo-fi')"))
        self.assertEqual(missing.status_code, 400)
        ok = self.post("/admin/tasks/new", self.task_form(
            slug="custom-insert", kind="modify",
            solution_sql="INSERT INTO genres (Name) VALUES ('Lo-fi')",
            check_sql="SELECT Name FROM genres WHERE GenreId > 25"))
        self.assertEqual(ok.status_code, 302)

        with self.assertRaises(sqlite3.IntegrityError):
            self.execute("UPDATE tasks SET check_sql = NULL WHERE slug = 'custom-insert'")

    def test_last_admin_cannot_be_demoted(self):
        self.make_staff()
        admin_id = self.query("SELECT id FROM users")[0][0]
        response = self.post("/admin/users", {"user_id": admin_id, "role": "student"},
                             follow_redirects=True)
        self.assertIn("последнего администратора", response.get_data(as_text=True))
        self.assertEqual(self.query("SELECT role FROM users")[0][0], "admin")

    def test_group_code_is_immutable(self):
        admin_client = self.make_staff()
        self.post("/admin/groups", {"name": "Группа 1"}, client=admin_client)
        with self.assertRaises(sqlite3.IntegrityError):
            self.execute("UPDATE study_groups SET join_code = 'AAAAAAAA'")

    def test_reports_render_with_data_and_group_filter(self):
        student = self.app.test_client()
        admin_client = self.make_staff()
        self.post("/admin/groups", {"name": "Группа 1"}, client=admin_client)
        group_id, code = self.query("SELECT id, join_code FROM study_groups")[0]
        self.register(email="s1@example.com", code=code, client=student)
        self.solve_brazil(client=student)

        for url in ("/reports", f"/reports?group={group_id}"):
            with self.subTest(url=url):
                response = admin_client.get(url)
                html = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 200)
                self.assertIn("Рейтинг студентов", html)
                self.assertIn("RANK() OVER", html)
                self.assertIn("Иван Петров", html)
                self.assertEqual(html.count('class="panel report"'), 10)
                self.assertIn("Сравнение учебных баз", html)
                self.assertIn("Прокат фильмов", html)

    def test_console_is_read_only_and_admin_only(self):
        self.make_staff()
        ok = self.post("/admin/console", {"sql": "SELECT COUNT(*) AS n FROM v_task_stats"})
        self.assertIn("<code>n</code>", ok.get_data(as_text=True))
        for sql in ("DELETE FROM attempts", "UPDATE users SET role = 'student'"):
            with self.subTest(sql=sql):
                html = self.post("/admin/console", {"sql": sql}).get_data(as_text=True)
                self.assertIn("query-message--error", html)
        self.assertEqual(self.query("SELECT role FROM users")[0][0], "admin")


class SandboxTests(AppTestCase):
    def test_reference_solutions_of_modify_tasks_pass_through_routes(self):
        for slug in ("insert-genre", "create-reviews-table", "alter-add-age",
                     "update-jazz-prices", "delete-tv-show-links",
                     "insert-select-top-customers"):
            with self.subTest(slug=slug), self.app.app_context():
                solution = get_task(slug)["solution_sql"]
            with self.subTest(slug=slug):
                html = self.post(f"/tasks/{slug}/check", {"sql": solution}).get_data(as_text=True)
                self.assertIn("Верно!", html)
                self.assertIn("Изменено строк", html)

    def test_sandbox_does_not_touch_real_database_between_runs(self):
        marker = "Sandbox Marker Genre"
        self.post("/tasks/insert-genre/run", {"sql": f"INSERT INTO genres (Name) VALUES ('{marker}');"})
        html = self.post("/tasks/insert-genre/run", {"sql": "SELECT 1;"}).get_data(as_text=True)
        self.assertNotIn(marker, html)
        connection = sqlite3.connect(CHINOOK_DATABASE.as_uri() + "?mode=ro", uri=True)
        try:
            self.assertEqual(connection.execute(
                "SELECT COUNT(*) FROM genres WHERE Name = ?", (marker,)).fetchone()[0], 0)
        finally:
            connection.close()

    def test_wrong_update_scope_is_rejected(self):
        html = self.post("/tasks/update-jazz-prices/check", {
            "sql": "UPDATE tracks SET UnitPrice = ROUND(UnitPrice * 1.10, 2);"
        }).get_data(as_text=True)
        self.assertIn("Неверно", html)

    def test_dangerous_commands_are_denied(self):
        scratch = Path(self.temporary_directory.name)
        for sql in (
            f"ATTACH DATABASE '{scratch / 'x.db'}' AS x;",
            f"VACUUM INTO '{scratch / 'copy.db'}';",
            "PRAGMA writable_schema = 1;",
            "CREATE TRIGGER t AFTER INSERT ON genres BEGIN SELECT 1; END;",
            "SELECT load_extension('evil');",
        ):
            with self.subTest(sql=sql):
                html = self.post("/tasks/insert-genre/run", {"sql": sql}).get_data(as_text=True)
                self.assertIn("query-message--error", html)
        self.assertFalse((scratch / "x.db").exists())
        self.assertFalse((scratch / "copy.db").exists())

    def test_runaway_insert_is_stopped_by_size_limit(self):
        html = self.post("/tasks/insert-genre/run", {"sql": (
            "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) "
            "INSERT INTO genres (Name) SELECT 'g' || i FROM n;"
        )}).get_data(as_text=True)
        self.assertTrue("Превышен лимит" in html or "Превышено время" in html)

    def test_slow_script_times_out(self):
        self.app.config["SQL_TIMEOUT_SECONDS"] = 0.1
        html = self.post("/tasks/insert-genre/run", {"sql": (
            "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) "
            "SELECT COUNT(*) FROM n;"
        )}).get_data(as_text=True)
        self.assertIn("Превышено время", html)


class SqlLogAndCatalogTests(AppTestCase):
    def test_sql_log_lists_queries_and_hides_secrets_and_solution(self):
        self.register()
        html = self.post("/tasks/customers-brazil/check",
                         {"sql": "SELECT 1 AS wrong"}).get_data(as_text=True)
        self.assertIn("SQL-журнал страницы", html)
        self.assertIn("chinook.db · только чтение", html)
        self.assertIn("SELECT 1 AS wrong", html)
        self.assertNotIn("WHERE Country = &#39;Brazil&#39;", html.split("SQL-журнал")[1])
        self.assertNotIn(self.client_id(), html)
        self.assertIn("‹client_id›", html)

        self.logout()
        login_page = self.login(password="wrong-password").get_data(as_text=True)
        self.assertNotIn("scrypt:", login_page)
        self.assertNotIn("pbkdf2:", login_page)

    def test_catalog_filters_by_tag_status_kind_and_escapes_like(self):
        all_html = self.client.get("/catalog").get_data(as_text=True)
        self.assertIn("Найдено заданий: 145", all_html)

        modify = self.client.get("/catalog?kind=modify").get_data(as_text=True)
        self.assertIn("Найдено заданий: 25", modify)

        sakila = self.client.get("/catalog?db=sakila").get_data(as_text=True)
        self.assertIn("Найдено заданий: 42", sakila)
        cinema = self.client.get("/catalog?db=cinema").get_data(as_text=True)
        self.assertIn("Найдено заданий: 41", cinema)
        chinook_modify = self.client.get("/catalog?db=chinook&kind=modify").get_data(as_text=True)
        self.assertIn("Найдено заданий: 11", chinook_modify)

        tagged = self.client.get("/catalog?tag=window").get_data(as_text=True)
        found = int(re.search(r"Найдено заданий: (\d+)", tagged).group(1))
        self.assertGreater(found, 0)
        self.assertLess(found, 145)

        literal_percent = self.query(
            "SELECT COUNT(*) FROM tasks WHERE is_active = 1 AND "
            "(instr(title, '%') > 0 OR instr(prompt, '%') > 0)"
        )[0][0]
        self.assertLess(literal_percent, 145)
        percent = self.client.get("/catalog?q=%25").get_data(as_text=True)
        self.assertIn(f"Найдено заданий: {literal_percent}", percent)

        self.solve_brazil()
        solved = self.client.get("/catalog?status=solved").get_data(as_text=True)
        self.assertIn("Найдено заданий: 1", solved)
        unsolved = self.client.get("/catalog?status=unsolved").get_data(as_text=True)
        self.assertIn("Найдено заданий: 144", unsolved)

    def test_task_page_shows_tags_solved_banner_and_reload_attempt(self):
        self.solve_brazil()
        attempt_id = self.query("SELECT id FROM attempts")[0][0]
        html = self.client.get("/tasks/customers-brazil").get_data(as_text=True)
        self.assertIn("solved-banner", html)
        self.assertIn("Последние попытки", html)
        self.assertIn("tag--small", html)

        reloaded = self.client.get(f"/tasks/customers-brazil?attempt={attempt_id}").get_data(as_text=True)
        editor = re.search(r"<textarea\b[^>]*>(.*?)</textarea>", reloaded, re.DOTALL).group(1)
        self.assertIn("WHERE Country = &#39;Brazil&#39;", editor)

        other = self.app.test_client()
        foreign = other.get(f"/tasks/customers-brazil?attempt={attempt_id}").get_data(as_text=True)
        foreign_editor = re.search(r"<textarea\b[^>]*>(.*?)</textarea>", foreign, re.DOTALL).group(1)
        self.assertEqual(foreign_editor, "")

    def test_attempt_history_is_immutable(self):
        self.solve_brazil()
        with self.assertRaises(sqlite3.IntegrityError):
            self.execute("UPDATE attempts SET status = 'incorrect'")


class MigrationTests(unittest.TestCase):
    def test_legacy_database_is_upgraded_without_losing_history(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "app.db"
            legacy = sqlite3.connect(path)
            legacy.executescript(LEGACY_SCHEMA)
            legacy.close()
            with mock.patch.dict(os.environ, {"SECRET_KEY": SECRET}):
                app = create_app({
                    "TESTING": True,
                    "DATABASE": str(path),
                    "CHINOOK_DATABASE": str(CHINOOK_DATABASE),
                })
            with app.app_context():
                connection = get_app_db()
                columns = {row[1] for row in connection.execute("PRAGMA table_info(tasks)")}
                self.assertTrue({"source", "kind", "check_sql"} <= columns)
                self.assertEqual(connection.execute(
                    "SELECT COUNT(*) FROM attempts WHERE client_id = 'legacy-client'").fetchone()[0], 2)
                solved = connection.execute(
                    "SELECT attempts_to_solve FROM solved_tasks WHERE client_id = 'legacy-client'"
                ).fetchall()
                self.assertEqual([row[0] for row in solved], [2])
                self.assertEqual(connection.execute(
                    "SELECT COUNT(*) FROM tasks WHERE is_active = 1").fetchone()[0], 145)
                self.assertEqual(connection.execute(
                    "SELECT COUNT(*) FROM topics WHERE dataset_id IS NULL").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
