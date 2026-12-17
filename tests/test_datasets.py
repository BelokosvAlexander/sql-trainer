"""Три учебные базы: выбор на главной, страницы баз, схемы и выполнение
запросов именно на той базе, к которой относится задание."""

import hashlib
import sqlite3
from pathlib import Path

from app.datasets import DATASETS
from app.sakila_tasks import SAKILA_TASKS

from test_accounts_admin import AppTestCase

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAKILA_FILE = PROJECT_ROOT / "data" / "sakila.db"


def sakila_task(slug):
    return next(task for task in SAKILA_TASKS if task["slug"] == slug)


class DatasetTests(AppTestCase):
    def test_home_page_offers_both_databases(self):
        html = self.client.get("/").get_data(as_text=True)
        self.assertIn("Выберите базу для практики", html)
        for slug in DATASETS:
            self.assertIn(f'href="/db/{slug}"', html)
            self.assertIn(f'href="/schema/{slug}"' if slug != "chinook" else 'href="/schema"', html)
        self.assertIn("Прокат фильмов", html)
        self.assertIn("Музыкальный магазин", html)

    def test_dataset_page_lists_only_its_topics(self):
        response = self.client.get("/db/sakila")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("/topics/sakila-basics", html)
        self.assertIn("/topics/sakila-modify", html)
        self.assertNotIn('href="/topics/basics"', html)
        self.assertIn("/tasks/sakila-long-pg13", html)  # кнопка «Начать»

        chinook = self.client.get("/db/chinook").get_data(as_text=True)
        self.assertIn('href="/topics/basics"', chinook)
        self.assertNotIn("/topics/sakila-basics", chinook)
        self.assertEqual(self.client.get("/db/northwind").status_code, 404)

    def test_schema_pages_for_each_database(self):
        sakila = self.client.get("/schema/sakila").get_data(as_text=True)
        self.assertIn("<code>rental</code>", sakila)
        self.assertIn("<code>film_actor</code>", sakila)
        self.assertNotIn("<code>invoice_items</code>", sakila)
        chinook = self.client.get("/schema").get_data(as_text=True)
        self.assertIn("<code>invoice_items</code>", chinook)
        self.assertEqual(self.client.get("/schema/unknown").status_code, 404)

    def test_task_runs_on_its_own_database(self):
        task = sakila_task("sakila-long-pg13")
        page = self.client.get("/tasks/sakila-long-pg13").get_data(as_text=True)
        self.assertIn("база Sakila", page)
        self.assertIn('href="/schema/sakila"', page)

        checked = self.post(
            "/tasks/sakila-long-pg13/check", {"sql": task["solution"]}
        ).get_data(as_text=True)
        self.assertIn("Верно", checked)
        self.assertIn("sakila.db · только чтение", checked)

        # Таблицы Chinook в задании Sakila недоступны.
        wrong_db = self.post(
            "/tasks/sakila-long-pg13/run", {"sql": "SELECT * FROM tracks"}
        ).get_data(as_text=True)
        self.assertIn("no such table: tracks", wrong_db)

    def test_sakila_sandbox_does_not_change_the_file(self):
        before = hashlib.sha256(SAKILA_FILE.read_bytes()).hexdigest()
        task = sakila_task("sakila-delete-idle-copies")
        html = self.post(
            "/tasks/sakila-delete-idle-copies/check", {"sql": task["solution"]}
        ).get_data(as_text=True)
        self.assertIn("Верно", html)
        self.assertIn("sakila.db · песочница", html)

        # «Удалить всё» — неверное решение, проверка это замечает.
        wrong = self.post(
            "/tasks/sakila-delete-idle-copies/check", {"sql": "DELETE FROM inventory"}
        ).get_data(as_text=True)
        self.assertNotIn("Верно!", wrong)
        self.assertEqual(hashlib.sha256(SAKILA_FILE.read_bytes()).hexdigest(), before)

        with sqlite3.connect(f"file:{SAKILA_FILE}?mode=ro", uri=True) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM inventory").fetchone()[0], 4581)

    def test_catalog_filters_by_database_and_neighbours_stay_inside(self):
        html = self.client.get("/catalog?db=sakila").get_data(as_text=True)
        self.assertIn("Найдено заданий: 42", html)
        self.assertNotIn("/tasks/customers-brazil", html)
        # Последнее задание Chinook не ведёт «дальше» в Sakila.
        last_chinook = self.client.get("/tasks/design-playlist-upsert").get_data(as_text=True)
        self.assertNotIn("/tasks/sakila-", last_chinook)

    def test_every_topic_belongs_to_a_dataset(self):
        rows = self.query(
            "SELECT d.slug, COUNT(*) FROM topics AS p JOIN datasets AS d ON d.id = p.dataset_id "
            "GROUP BY d.slug ORDER BY d.slug"
        )
        self.assertEqual([tuple(row) for row in rows], [("chinook", 12), ("cinema", 12), ("sakila", 12)])
        with self.assertRaisesRegex(sqlite3.IntegrityError, "учебной базе"):
            self.execute(
                "INSERT INTO topics (slug, title, position) VALUES ('orphan', 'Без базы', 5000)"
            )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "учебной базе"):
            self.execute("UPDATE topics SET dataset_id = NULL WHERE slug = 'basics'")

    def test_admin_creates_topic_in_sakila_and_verifies_on_sakila(self):
        self.make_staff()
        response = self.post(
            "/admin/topics",
            {"dataset": "sakila", "slug": "sakila-extra", "title": "Дополнительно", "description": ""},
        )
        self.assertEqual(response.status_code, 302)
        row = self.query(
            "SELECT d.slug FROM topics p JOIN datasets d ON d.id = p.dataset_id WHERE p.slug = 'sakila-extra'"
        )
        self.assertEqual(row[0][0], "sakila")
        topics_page = self.client.get("/admin/topics").get_data(as_text=True)
        self.assertIn("Sakila", topics_page)


class CinemaDatasetTests(AppTestCase):
    CINEMA_FILE = PROJECT_ROOT / "data" / "cinema.db"

    def test_cinema_is_offered_and_tasks_run_on_it(self):
        home = self.client.get("/").get_data(as_text=True)
        self.assertIn('href="/db/cinema"', home)
        self.assertIn("Сеть кинотеатров", home)
        page = self.client.get("/db/cinema").get_data(as_text=True)
        self.assertIn("/topics/cinema-design", page)
        self.assertIn("scripts/build_cinema.py", page)
        checked = self.post(
            "/tasks/cinema-adult-films/check",
            {"sql": "SELECT film_id, title, duration_min FROM films WHERE age_rating = '18+' ORDER BY title"},
        ).get_data(as_text=True)
        self.assertIn("Верно", checked)
        self.assertIn("cinema.db · только чтение", checked)

    def test_cinema_constraints_hold_in_sandbox_and_file_is_untouched(self):
        from app.datasets import DATASETS
        before = hashlib.sha256(self.CINEMA_FILE.read_bytes()).hexdigest()
        self.assertEqual(before, DATASETS["cinema"].sha256)
        # Повторная продажа уже занятого места нарушает UNIQUE и откатывает транзакцию.
        with sqlite3.connect(f"file:{self.CINEMA_FILE}?mode=ro", uri=True) as connection:
            seat = connection.execute(
                "SELECT seat_id FROM tickets WHERE screening_id = 2314 ORDER BY seat_id LIMIT 1"
            ).fetchone()[0]
        html = self.post(
            "/tasks/cinema-sell-two-tickets/check",
            {"sql": "BEGIN;\nINSERT INTO tickets (screening_id, seat_id, customer_id, price, sold_at, status) "
                    f"VALUES (2314, 687, 15, 1400, '2026-11-30 20:00:00', 'paid'), (2314, {seat}, 15, 1400, '2026-11-30 20:00:00', 'paid');\nCOMMIT;"},
        ).get_data(as_text=True)
        self.assertIn("UNIQUE constraint failed", html)
        correct = self.post(
            "/tasks/cinema-promo-codes-table/check",
            {"sql": "CREATE TABLE promo_codes (code TEXT PRIMARY KEY, discount_pct INTEGER NOT NULL "
                    "CHECK (discount_pct BETWEEN 1 AND 50), valid_until TEXT NOT NULL, "
                    "cinema_id INTEGER REFERENCES cinemas(cinema_id));"},
        ).get_data(as_text=True)
        self.assertIn("Верно", correct)
        index = self.post(
            "/tasks/sakila-payment-date-index/check",
            {"sql": "create index idx_payment_date on payment(payment_date)"},
        ).get_data(as_text=True)
        self.assertIn("Верно", index)
        self.assertEqual(hashlib.sha256(self.CINEMA_FILE.read_bytes()).hexdigest(), before)
