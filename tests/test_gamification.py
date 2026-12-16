from app.gamification import LEVELS, get_player, get_streak, task_xp

from test_accounts_admin import AppTestCase, BRAZIL_SOLUTION


class GamificationTests(AppTestCase):
    def solve_directly(self, client_id, where_sql):
        """Верная попытка напрямую в базе: триггер сам заполнит solved_tasks."""
        self.execute(
            "INSERT INTO attempts (task_id, client_id, sql_text, action, status, is_correct) "
            f"SELECT id, ?, 'SELECT 1', 'check', 'correct', 1 FROM tasks WHERE {where_sql}",
            (client_id,),
        )

    def test_xp_awarded_once_with_first_try_bonus(self):
        html = self.solve_brazil().get_data(as_text=True)
        self.assertIn('class="reward"', html)
        self.assertIn("+15", html)
        with self.app.app_context():
            player = get_player(self.client_id())
        self.assertEqual(player["xp"], task_xp(1, 1))
        self.assertEqual(player["level"], 1)

        again = self.solve_brazil().get_data(as_text=True)
        self.assertNotIn('class="reward"', again)
        with self.app.app_context():
            self.assertEqual(get_player(self.client_id())["xp"], 15)

    def test_no_bonus_after_wrong_attempt_and_level_up(self):
        self.post("/tasks/customers-brazil/check", {"sql": "SELECT 1"})
        self.solve_brazil()
        with self.app.app_context():
            self.assertEqual(get_player(self.client_id())["xp"], 10)
        self.solve_directly(self.client_id(), "difficulty = 3 ORDER BY id LIMIT 1")
        with self.app.app_context():
            player = get_player(self.client_id())
        self.assertEqual(player["xp"], 45)
        self.assertEqual((player["level"], player["title"]), (2, "Кадет"))
        self.assertEqual(player["next_min_xp"], 80)

    def test_max_level_has_no_next(self):
        self.solve_directly("maxed", "1 = 1")
        with self.app.app_context():
            player = get_player("maxed")
        self.assertEqual(player["level"], len(LEVELS))
        self.assertIsNone(player["next_min_xp"])
        self.assertEqual(player["level_percent"], 100)

    def test_streak_counts_consecutive_days_and_breaks_on_gap(self):
        task_id = self.query("SELECT id FROM tasks LIMIT 1")[0][0]
        for shift in ("-0 days", "-1 days", "-2 days", "-5 days", "-6 days", "-7 days", "-8 days"):
            self.execute(
                "INSERT INTO attempts (task_id, client_id, sql_text, action, status, is_correct, created_at) "
                "VALUES (?, 'streaker', 'SELECT 1', 'check', 'correct', 1, "
                "strftime('%Y-%m-%dT%H:%M:%fZ', 'now', ?))",
                (task_id, shift),
            )
        with self.app.app_context():
            streak = get_streak("streaker")
            empty = get_streak("nobody")
        self.assertEqual(streak["current"], 3)
        self.assertEqual(streak["best"], 4)
        self.assertTrue(streak["today_done"])
        self.assertEqual(len(streak["week"]), 7)
        self.assertEqual((empty["current"], empty["best"], empty["today_done"]), (0, 0, False))

    def test_progress_page_and_header_chip(self):
        self.solve_brazil()
        html = self.client.get("/progress").get_data(as_text=True)
        self.assertIn("Мой прогресс", html)
        self.assertIn("Новобранец", html)
        self.assertIn("Архитектор БД", html)
        self.assertIn('content="noindex,follow"', html)
        self.assertRegex(html, r"week-strip__day[^\"]*is-active")
        index = self.client.get("/").get_data(as_text=True)
        self.assertRegex(index, r"player-chip__level\">LVL 1<")
        self.assertIn("15 XP", index)

    def test_levels_table_constraints(self):
        import sqlite3

        self.assertEqual(len(self.query("SELECT * FROM levels")), len(LEVELS))
        with self.assertRaises(sqlite3.IntegrityError):
            self.execute("INSERT INTO levels (level, title, min_xp) VALUES (99, 'X', -5)")
