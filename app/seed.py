from .datasets import DATASETS
from .extra_tasks import NEW_TASKS, NEW_TOPICS
from .more_tasks import MORE_TASKS, MORE_TOPICS
from .sakila_tasks import SAKILA_TASKS, SAKILA_TOPICS
from .practice_tasks import PRACTICE_TASKS, PRACTICE_TOPICS
from .cinema_tasks import CINEMA_TASKS, CINEMA_TOPICS
from .tags import set_task_tags, sync_tag_catalog


TOPICS = [
    (
        "basics",
        "Основы SELECT",
        "Фильтрация, вычисления, сортировка и ограничение результатов.",
        1,
    ),
    (
        "joins",
        "Соединения и агрегация",
        "INNER JOIN, LEFT JOIN, самосоединения, GROUP BY и HAVING.",
        2,
    ),
    (
        "advanced",
        "Подзапросы и оконные функции",
        "Скалярные подзапросы, CTE, нумерация строк и нарастающие итоги.",
        3,
    ),
] + NEW_TOPICS + MORE_TOPICS + SAKILA_TOPICS + PRACTICE_TOPICS + CINEMA_TOPICS

TASKS = [
    {
        "topic": "basics",
        "slug": "customers-brazil",
        "title": "Клиенты из Бразилии",
        "prompt": (
            "Выведите всех клиентов, у которых Country = 'Brazil'. "
            "Требуемые столбцы: CustomerId, FirstName, LastName, City, Email. "
            "Сортировка: LastName, FirstName и CustomerId по возрастанию."
        ),
        "hint": (
            "Используйте WHERE для страны. Добавьте CustomerId в конец ORDER BY, "
            "чтобы порядок был однозначным."
        ),
        "starter": (
            "SELECT\n    CustomerId,\n    FirstName,\n    LastName,\n"
            "    City,\n    Email\nFROM customers;"
        ),
        "solution": (
            "SELECT CustomerId, FirstName, LastName, City, Email\n"
            "FROM customers\n"
            "WHERE Country = 'Brazil'\n"
            "ORDER BY LastName ASC, FirstName ASC, CustomerId ASC;"
        ),
        "position": 1,
    },
    {
        "topic": "basics",
        "slug": "longest-tracks",
        "title": "Длительность и размер самых длинных треков",
        "prompt": (
            "Выведите 15 самых длинных треков. Рассчитайте длительность в минутах "
            "и размер в мебибайтах, округлив оба значения до двух знаков. "
            "Столбцы: TrackId, TrackName, DurationMinutes, SizeMiB. "
            "Сортировка: Milliseconds по убыванию, затем TrackId по возрастанию."
        ),
        "hint": (
            "Одна минута — 60000.0 миллисекунд, один МиБ — 1048576.0 байт. "
            "Сортируйте по исходной длительности, а не по округлённому значению."
        ),
        "starter": "SELECT TrackId, Name FROM tracks LIMIT 15;",
        "solution": (
            "SELECT TrackId, Name AS TrackName,\n"
            "       ROUND(Milliseconds / 60000.0, 2) AS DurationMinutes,\n"
            "       ROUND(Bytes / 1048576.0, 2) AS SizeMiB\n"
            "FROM tracks\n"
            "ORDER BY Milliseconds DESC, TrackId ASC\n"
            "LIMIT 15;"
        ),
        "position": 2,
    },
    {
        "topic": "basics",
        "slug": "invoices-2012",
        "title": "Счета 2012 года с надбавкой",
        "prompt": (
            "Среди счетов 2012 года с Total >= 10 выведите не более 20 счетов с "
            "наибольшей суммой. Добавьте TotalWithMarkup — сумму с надбавкой 20 %, округлённую "
            "до двух знаков. Столбцы: InvoiceId, InvoiceDate, BillingCity, Total, "
            "TotalWithMarkup. Сортировка: Total DESC, InvoiceId ASC."
        ),
        "hint": (
            "Задайте год полуинтервалом: >= '2012-01-01' и < '2013-01-01'. "
            "Для надбавки используйте ROUND(Total * 1.20, 2)."
        ),
        "starter": (
            "SELECT InvoiceId, InvoiceDate, BillingCity, Total\n"
            "FROM invoices\nLIMIT 20;"
        ),
        "solution": (
            "SELECT InvoiceId, InvoiceDate, BillingCity, Total,\n"
            "       ROUND(Total * 1.20, 2) AS TotalWithMarkup\n"
            "FROM invoices\n"
            "WHERE InvoiceDate >= '2012-01-01'\n"
            "  AND InvoiceDate < '2013-01-01'\n"
            "  AND Total >= 10\n"
            "ORDER BY Total DESC, InvoiceId ASC\n"
            "LIMIT 20;"
        ),
        "position": 3,
    },
    {
        "topic": "basics",
        "slug": "love-tracks",
        "title": "Треки со словом Love",
        "prompt": (
            "Найдите не более 20 треков стоимостью 0.99, в названии которых "
            "встречается love. Столбцы: TrackId, TrackName, Composer, UnitPrice. "
            "Сортировка: TrackName, затем TrackId по возрастанию."
        ),
        "hint": (
            "Используйте Name LIKE '%love%'. Символ % обозначает любую "
            "последовательность символов; отсутствующий композитор остаётся NULL."
        ),
        "starter": (
            "SELECT TrackId, Name AS TrackName, Composer, UnitPrice\n"
            "FROM tracks\nWHERE UnitPrice = 0.99\nLIMIT 20;"
        ),
        "solution": (
            "SELECT TrackId, Name AS TrackName, Composer, UnitPrice\n"
            "FROM tracks\n"
            "WHERE UnitPrice = 0.99 AND Name LIKE '%love%'\n"
            "ORDER BY Name ASC, TrackId ASC\n"
            "LIMIT 20;"
        ),
        "position": 4,
    },
    {
        "topic": "joins",
        "slug": "tracks-albums-artists",
        "title": "Треки с альбомами и исполнителями",
        "prompt": (
            "Выведите 25 треков с наибольшей ценой; при равной цене первыми "
            "идут более длинные. Столбцы: TrackId, TrackName, AlbumTitle, "
            "ArtistName, UnitPrice. Сортировка: цена и длительность по убыванию, "
            "затем TrackId по возрастанию."
        ),
        "hint": (
            "Исполнитель связан с треком через альбом: соедините tracks с albums, "
            "а затем albums с artists."
        ),
        "starter": (
            "SELECT t.TrackId, t.Name AS TrackName, t.UnitPrice\n"
            "FROM tracks AS t\nLIMIT 25;"
        ),
        "solution": (
            "SELECT t.TrackId, t.Name AS TrackName, al.Title AS AlbumTitle,\n"
            "       ar.Name AS ArtistName, t.UnitPrice\n"
            "FROM tracks AS t\n"
            "JOIN albums AS al ON al.AlbumId = t.AlbumId\n"
            "JOIN artists AS ar ON ar.ArtistId = al.ArtistId\n"
            "ORDER BY t.UnitPrice DESC, t.Milliseconds DESC, t.TrackId ASC\n"
            "LIMIT 25;"
        ),
        "position": 1,
    },
    {
        "topic": "joins",
        "slug": "playlist-track-counts",
        "title": "Количество треков в каждом плейлисте",
        "prompt": (
            "Для каждого плейлиста выведите число треков, включая пустые "
            "плейлисты с нулём. Столбцы: PlaylistId, PlaylistName, TrackCount. "
            "Сортировка: TrackCount по убыванию, затем название и PlaylistId "
            "по возрастанию."
        ),
        "hint": (
            "Нужен LEFT JOIN и COUNT(pt.TrackId), а не COUNT(*): иначе пустой "
            "плейлист получит одну строку вместо нуля."
        ),
        "starter": (
            "SELECT p.PlaylistId, p.Name AS PlaylistName\n"
            "FROM playlists AS p;"
        ),
        "solution": (
            "SELECT p.PlaylistId, p.Name AS PlaylistName,\n"
            "       COUNT(pt.TrackId) AS TrackCount\n"
            "FROM playlists AS p\n"
            "LEFT JOIN playlist_track AS pt ON pt.PlaylistId = p.PlaylistId\n"
            "GROUP BY p.PlaylistId, p.Name\n"
            "ORDER BY TrackCount DESC, p.Name ASC, p.PlaylistId ASC;"
        ),
        "position": 2,
    },
    {
        "topic": "joins",
        "slug": "employee-managers",
        "title": "Сотрудники и их руководители",
        "prompt": (
            "Выведите полное имя каждого сотрудника, идентификатор и полное имя "
            "руководителя. Сотрудник без руководителя должен остаться с NULL. "
            "Столбцы: EmployeeId, EmployeeName, ManagerId, ManagerName. "
            "Сортировка: фамилия, имя, EmployeeId по возрастанию."
        ),
        "hint": (
            "Это самосоединение employees с двумя псевдонимами. Используйте "
            "LEFT JOIN, чтобы не потерять сотрудника без руководителя."
        ),
        "starter": (
            "SELECT EmployeeId, FirstName, LastName, ReportsTo\n"
            "FROM employees;"
        ),
        "solution": (
            "SELECT e.EmployeeId,\n"
            "       e.FirstName || ' ' || e.LastName AS EmployeeName,\n"
            "       e.ReportsTo AS ManagerId,\n"
            "       m.FirstName || ' ' || m.LastName AS ManagerName\n"
            "FROM employees AS e\n"
            "LEFT JOIN employees AS m ON m.EmployeeId = e.ReportsTo\n"
            "ORDER BY e.LastName ASC, e.FirstName ASC, e.EmployeeId ASC;"
        ),
        "position": 3,
    },
    {
        "topic": "joins",
        "slug": "loyal-customers",
        "title": "Клиенты с достаточным числом счетов",
        "prompt": (
            "Выведите клиентов с не менее чем семью счетами и общей суммой "
            "строго больше 40. Столбцы: CustomerId, CustomerName, InvoiceCount, "
            "TotalSpent. Сортировка: сумма по убыванию, затем CustomerId."
        ),
        "hint": (
            "Сгруппируйте счета по клиенту. Условия на COUNT и SUM записываются "
            "в HAVING после GROUP BY."
        ),
        "starter": (
            "SELECT c.CustomerId, c.FirstName, c.LastName, i.Total\n"
            "FROM customers AS c\n"
            "JOIN invoices AS i ON i.CustomerId = c.CustomerId;"
        ),
        "solution": (
            "SELECT c.CustomerId,\n"
            "       c.FirstName || ' ' || c.LastName AS CustomerName,\n"
            "       COUNT(i.InvoiceId) AS InvoiceCount,\n"
            "       ROUND(SUM(i.Total), 2) AS TotalSpent\n"
            "FROM customers AS c\n"
            "JOIN invoices AS i ON i.CustomerId = c.CustomerId\n"
            "GROUP BY c.CustomerId, c.FirstName, c.LastName\n"
            "HAVING COUNT(i.InvoiceId) >= 7 AND SUM(i.Total) > 40\n"
            "ORDER BY TotalSpent DESC, c.CustomerId ASC;"
        ),
        "position": 4,
    },
    {
        "topic": "advanced",
        "slug": "longer-than-average",
        "title": "Треки длиннее среднего",
        "prompt": (
            "Среди треков длиннее средней длительности всех треков выведите "
            "20 самых коротких. Среднее вычислите скалярным подзапросом. "
            "Столбцы: TrackId, TrackName, Milliseconds. Сортировка: длительность "
            "по возрастанию, затем TrackId."
        ),
        "hint": (
            "Подзапрос SELECT AVG(Milliseconds) FROM tracks возвращает одно "
            "число и используется в правой части условия >."
        ),
        "starter": (
            "SELECT TrackId, Name AS TrackName, Milliseconds\n"
            "FROM tracks\nORDER BY Milliseconds ASC\nLIMIT 20;"
        ),
        "solution": (
            "SELECT TrackId, Name AS TrackName, Milliseconds\n"
            "FROM tracks\n"
            "WHERE Milliseconds > (SELECT AVG(Milliseconds) FROM tracks)\n"
            "ORDER BY Milliseconds ASC, TrackId ASC\n"
            "LIMIT 20;"
        ),
        "position": 1,
    },
    {
        "topic": "advanced",
        "slug": "top-customers-cte",
        "title": "Десять клиентов с наибольшей суммой через CTE",
        "prompt": (
            "В CTE рассчитайте для каждого клиента количество и сумму счетов, "
            "затем выберите 10 клиентов с наибольшей суммой. Столбцы: CustomerId, "
            "CustomerName, InvoiceCount, TotalSpent. Сортировка: сумма по убыванию, "
            "затем CustomerId."
        ),
        "hint": (
            "Соединение и группировку выполните внутри WITH CustomerTotals AS (...), "
            "а сортировку и LIMIT — во внешнем запросе."
        ),
        "starter": (
            "WITH CustomerTotals AS (\n"
            "    SELECT CustomerId, Total FROM invoices\n"
            ")\nSELECT * FROM CustomerTotals LIMIT 10;"
        ),
        "solution": (
            "WITH CustomerTotals AS (\n"
            "    SELECT c.CustomerId,\n"
            "           c.FirstName || ' ' || c.LastName AS CustomerName,\n"
            "           COUNT(i.InvoiceId) AS InvoiceCount,\n"
            "           ROUND(SUM(i.Total), 2) AS TotalSpent\n"
            "    FROM customers AS c\n"
            "    JOIN invoices AS i ON i.CustomerId = c.CustomerId\n"
            "    GROUP BY c.CustomerId, c.FirstName, c.LastName\n"
            ")\n"
            "SELECT CustomerId, CustomerName, InvoiceCount, TotalSpent\n"
            "FROM CustomerTotals\n"
            "ORDER BY TotalSpent DESC, CustomerId ASC\n"
            "LIMIT 10;"
        ),
        "position": 2,
    },
    {
        "topic": "advanced",
        "slug": "top-tracks-per-genre",
        "title": "Три самых длинных трека в каждом жанре",
        "prompt": (
            "Для каждого жанра выведите не более трёх самых длинных треков. "
            "При равной длительности раньше идёт меньший TrackId. Столбцы: GenreId, "
            "GenreName, TrackId, TrackName, Milliseconds, DurationRank. Сортировка: "
            "GenreName, затем DurationRank и TrackId по возрастанию."
        ),
        "hint": (
            "ROW_NUMBER() с PARTITION BY GenreId начинает нумерацию заново для "
            "каждого жанра. Фильтр DurationRank <= 3 находится во внешнем запросе."
        ),
        "starter": (
            "WITH RankedTracks AS (\n"
            "    SELECT TrackId, Name, GenreId, Milliseconds FROM tracks\n"
            ")\nSELECT * FROM RankedTracks LIMIT 20;"
        ),
        "solution": (
            "WITH RankedTracks AS (\n"
            "    SELECT TrackId, Name AS TrackName, GenreId, Milliseconds,\n"
            "           ROW_NUMBER() OVER (\n"
            "               PARTITION BY GenreId\n"
            "               ORDER BY Milliseconds DESC, TrackId ASC\n"
            "           ) AS DurationRank\n"
            "    FROM tracks\n"
            ")\n"
            "SELECT g.GenreId, g.Name AS GenreName, rt.TrackId, rt.TrackName,\n"
            "       rt.Milliseconds, rt.DurationRank\n"
            "FROM RankedTracks AS rt\n"
            "JOIN genres AS g ON g.GenreId = rt.GenreId\n"
            "WHERE rt.DurationRank <= 3\n"
            "ORDER BY g.Name ASC, rt.DurationRank ASC, rt.TrackId ASC;"
        ),
        "position": 3,
    },
    {
        "topic": "advanced",
        "slug": "monthly-running-revenue",
        "title": "Выручка по месяцам и нарастающий итог",
        "prompt": (
            "Сгруппируйте счета по месяцам YYYY-MM. Для каждого месяца выведите "
            "количество счетов, выручку и нарастающий итог от первого месяца до "
            "текущего. Столбцы: Month, InvoiceCount, Revenue, RunningTotal. "
            "Сортировка: Month по возрастанию."
        ),
        "hint": (
            "Сначала CTE получает одну строку на месяц через STRFTIME, затем "
            "оконная SUM с ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW "
            "вычисляет итог."
        ),
        "starter": (
            "WITH Monthly AS (\n"
            "    SELECT STRFTIME('%Y-%m', InvoiceDate) AS Month, Total\n"
            "    FROM invoices\n"
            ")\nSELECT * FROM Monthly;"
        ),
        "solution": (
            "WITH Monthly AS (\n"
            "    SELECT STRFTIME('%Y-%m', InvoiceDate) AS Month,\n"
            "           COUNT(*) AS InvoiceCount,\n"
            "           ROUND(SUM(Total), 2) AS Revenue\n"
            "    FROM invoices\n"
            "    GROUP BY STRFTIME('%Y-%m', InvoiceDate)\n"
            ")\n"
            "SELECT Month, InvoiceCount, Revenue,\n"
            "       ROUND(SUM(Revenue) OVER (\n"
            "           ORDER BY Month\n"
            "           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW\n"
            "       ), 2) AS RunningTotal\n"
            "FROM Monthly\n"
            "ORDER BY Month ASC;"
        ),
        "position": 4,
    },
] + NEW_TASKS + MORE_TASKS + SAKILA_TASKS + PRACTICE_TASKS + CINEMA_TASKS


DIFFICULTY_BY_TOPIC = {
    "basics": 1,
    "joins": 2,
    "advanced": 3,
    "text-dates": 2,
    "sales": 3,
    "set-subqueries": 3,
    "functions": 2,
    "modify": 2,
    "conditions": 2,
    "windows": 3,
    "recursion": 3,
    "design": 2,
}


def topic_dataset(topic_slug: str) -> str:
    """Учебная база темы определяется префиксом slug: sakila-… → sakila, cinema-… → cinema."""
    prefix = topic_slug.split("-", 1)[0]
    return prefix if prefix in DATASETS and prefix != topic_slug else "chinook"


def task_difficulty(task: dict) -> int:
    topic = task["topic"]
    if topic_dataset(topic) != "chinook":
        topic = topic.split("-", 1)[1]
    return task.get("difficulty", DIFFICULTY_BY_TOPIC[topic])


def seed_database(connection) -> None:
    from .gamification import sync_levels

    from .theory import sync_articles

    sync_levels(connection)
    _seed_datasets(connection)
    _seed_catalog(connection)
    sync_articles(connection)


def _seed_datasets(connection) -> None:
    connection.execute("UPDATE datasets SET position = -1000 - id")
    for item in DATASETS.values():
        connection.execute(
            """
            INSERT INTO datasets (slug, title, subtitle, description, file_name, position)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                title = excluded.title,
                subtitle = excluded.subtitle,
                description = excluded.description,
                file_name = excluded.file_name,
                position = excluded.position
            """,
            (item.slug, item.title, item.subtitle, item.description,
             item.file_name, item.position),
        )
    # Темы, созданные до появления нескольких баз, относятся к Chinook.
    connection.execute(
        "UPDATE topics SET dataset_id = (SELECT id FROM datasets WHERE slug = 'chinook') "
        "WHERE dataset_id IS NULL"
    )


def _seed_catalog(connection) -> None:
    """Синхронизирует встроенный каталог (source = 'seed') с кодом.

    Темы и задания, созданные или изменённые через админ-панель,
    помечены source = 'custom' и при перезапуске не перезаписываются.
    """
    # Сначала освобождаем уникальные позиции встроенных записей: их можно
    # переставлять между запусками, не сталкиваясь с конфликтами UNIQUE.
    connection.execute(
        "UPDATE topics SET position = -1000000 - id WHERE source = 'seed'"
    )
    connection.execute(
        "UPDATE tasks SET position = -1000000 - id WHERE source = 'seed'"
    )
    for slug, title, description, position in TOPICS:
        connection.execute(
            """
            INSERT INTO topics (dataset_id, slug, title, description, position, source)
            VALUES ((SELECT id FROM datasets WHERE slug = ?), ?, ?, ?, ?, 'seed')
            ON CONFLICT(slug) DO UPDATE SET
                dataset_id = excluded.dataset_id,
                title = excluded.title,
                description = excluded.description,
                position = excluded.position
            WHERE topics.source = 'seed'
            """,
            (topic_dataset(slug), slug, title, description, position),
        )
    sync_tag_catalog(connection)
    for task in TASKS:
        topic_id = connection.execute(
            "SELECT id FROM topics WHERE slug = ?",
            (task["topic"],),
        ).fetchone()[0]
        connection.execute(
            """
            INSERT INTO tasks (
                topic_id, slug, title, prompt, hint, difficulty, starter_sql,
                solution_sql, order_matters, row_limit, position, is_active,
                source, kind, check_sql
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 200, ?, 1, 'seed', ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                topic_id = excluded.topic_id,
                title = excluded.title,
                prompt = excluded.prompt,
                hint = excluded.hint,
                difficulty = excluded.difficulty,
                starter_sql = excluded.starter_sql,
                solution_sql = excluded.solution_sql,
                order_matters = excluded.order_matters,
                row_limit = excluded.row_limit,
                position = excluded.position,
                is_active = excluded.is_active,
                kind = excluded.kind,
                check_sql = excluded.check_sql
            WHERE tasks.source = 'seed'
            """,
            (
                topic_id,
                task["slug"],
                task["title"],
                task["prompt"],
                task["hint"],
                task_difficulty(task),
                task["starter"],
                task["solution"],
                int(task.get("order_matters", True)),
                task["position"],
                task.get("kind", "query"),
                task.get("check"),
            ),
        )
        row = connection.execute(
            "SELECT id, solution_sql FROM tasks WHERE slug = ?", (task["slug"],)
        ).fetchone()
        set_task_tags(connection, row[0], row[1])
    active_slugs = [task["slug"] for task in TASKS]
    placeholders = ",".join("?" for _ in active_slugs)
    connection.execute(
        f"UPDATE tasks SET is_active = 0 "
        f"WHERE source = 'seed' AND slug NOT IN ({placeholders})",
        active_slugs,
    )
