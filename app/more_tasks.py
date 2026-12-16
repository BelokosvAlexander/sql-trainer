"""Задания по материалам семестра: объединения и подзапросы, встроенные
функции и пагинация, изменение данных в песочнице (INSERT, CREATE TABLE,
ALTER TABLE, UPDATE, DELETE, INSERT … SELECT).

Задания с kind = "modify" выполняются на временной копии Chinook в памяти:
после скрипта студента и после эталонного скрипта запускается один и тот же
проверочный запрос check, и результаты сравниваются.
"""

MORE_TOPICS = [
    (
        "set-subqueries",
        "Объединения и подзапросы",
        "UNION и эмуляция FULL OUTER JOIN, EXISTS и NOT EXISTS, коррелированные подзапросы и подзапрос в FROM.",
        6,
    ),
    (
        "functions",
        "Функции и пагинация",
        "Склейка и разбор строк, REPLACE, LENGTH, округление ROUND, CEIL и FLOOR, CASE, LIMIT с OFFSET.",
        7,
    ),
    (
        "modify",
        "Изменение данных (песочница)",
        "INSERT, CREATE TABLE, ALTER TABLE, UPDATE, DELETE и INSERT … SELECT на чистой копии базы.",
        8,
    ),
]


MORE_TASKS = [
    # ------------------------------------------------------------------ basics
    {
        "topic": "basics",
        "slug": "like-underscore",
        "title": "Шаблон LIKE с подчёркиванием",
        "prompt": (
            "Найдите треки, название которых состоит ровно из пяти символов и "
            "начинается с буквы S. Столбцы: TrackId, TrackName, Milliseconds. "
            "Сортировка: TrackName, затем TrackId по возрастанию."
        ),
        "hint": (
            "Символ _ в LIKE обозначает ровно один любой символ, а % — любое их "
            "количество. Шаблон для пяти символов на S: 'S____' (S и четыре _)."
        ),
        "starter": "SELECT TrackId, Name AS TrackName, Milliseconds\nFROM tracks;",
        "solution": (
            "SELECT TrackId, Name AS TrackName, Milliseconds\n"
            "FROM tracks\n"
            "WHERE Name LIKE 'S____'\n"
            "ORDER BY TrackName ASC, TrackId ASC;"
        ),
        "position": 6,
        "expected_columns": ["TrackId", "TrackName", "Milliseconds"],
        "tables": ["tracks"],
        "expected_rows": 9,
    },
    # ---------------------------------------------------------- set-subqueries
    {
        "topic": "set-subqueries",
        "slug": "contacts-union-all",
        "title": "Единый справочник контактов (UNION ALL)",
        "prompt": (
            "Соберите один список из клиентов из Канады и всех сотрудников. "
            "Столбцы: ContactType ('Клиент' или 'Сотрудник'), FullName (имя и "
            "фамилия через пробел), Email. Сортировка: ContactType, FullName, Email."
        ),
        "hint": (
            "Напишите два SELECT с одинаковым числом и порядком столбцов и "
            "объедините их через UNION ALL. ORDER BY ставится один раз — в конце."
        ),
        "starter": (
            "SELECT FirstName, LastName, Email FROM customers WHERE Country = 'Canada';"
        ),
        "solution": (
            "SELECT 'Клиент' AS ContactType,\n"
            "       FirstName || ' ' || LastName AS FullName, Email\n"
            "FROM customers\n"
            "WHERE Country = 'Canada'\n"
            "UNION ALL\n"
            "SELECT 'Сотрудник', FirstName || ' ' || LastName, Email\n"
            "FROM employees\n"
            "ORDER BY ContactType, FullName, Email;"
        ),
        "position": 1,
        "expected_columns": ["ContactType", "FullName", "Email"],
        "tables": ["customers", "employees"],
        "expected_rows": 16,
    },
    {
        "topic": "set-subqueries",
        "slug": "countries-full-outer-join",
        "title": "Страны клиентов и сотрудников (FULL OUTER JOIN)",
        "prompt": (
            "Для каждой страны, где есть клиенты или сотрудники, выведите число "
            "клиентов и число сотрудников; отсутствующие значения замените нулём. "
            "Столбцы: Country, CustomerCount, EmployeeCount. Сортировка: Country."
        ),
        "hint": (
            "Как на паре: полный список стран получите через UNION двух SELECT "
            "Country, а затем присоедините к нему две агрегированные выборки "
            "через LEFT JOIN. NULL превратите в 0 с помощью COALESCE."
        ),
        "starter": "SELECT Country, COUNT(*) FROM customers GROUP BY Country;",
        "solution": (
            "SELECT c.Country,\n"
            "       COALESCE(cs.CustomerCount, 0) AS CustomerCount,\n"
            "       COALESCE(es.EmployeeCount, 0) AS EmployeeCount\n"
            "FROM (SELECT Country FROM customers\n"
            "      UNION\n"
            "      SELECT Country FROM employees) AS c\n"
            "LEFT JOIN (SELECT Country, COUNT(*) AS CustomerCount\n"
            "           FROM customers GROUP BY Country) AS cs\n"
            "       ON cs.Country = c.Country\n"
            "LEFT JOIN (SELECT Country, COUNT(*) AS EmployeeCount\n"
            "           FROM employees GROUP BY Country) AS es\n"
            "       ON es.Country = c.Country\n"
            "ORDER BY c.Country;"
        ),
        "position": 2,
        "expected_columns": ["Country", "CustomerCount", "EmployeeCount"],
        "tables": ["customers", "employees"],
        "expected_rows": 24,
    },
    {
        "topic": "set-subqueries",
        "slug": "unsold-artists-not-exists",
        "title": "Исполнители без продаж (NOT EXISTS)",
        "prompt": (
            "Найдите исполнителей, у которых есть хотя бы один альбом, но ни один "
            "их трек ни разу не был продан. Столбцы: ArtistId, ArtistName. "
            "Сортировка: ArtistName, затем ArtistId."
        ),
        "hint": (
            "Используйте EXISTS для проверки наличия альбома и NOT EXISTS для "
            "отсутствия строк в invoice_items. NOT EXISTS безопаснее NOT IN, "
            "если в подзапросе могут встретиться NULL."
        ),
        "starter": "SELECT ArtistId, Name AS ArtistName\nFROM artists;",
        "solution": (
            "SELECT ar.ArtistId, ar.Name AS ArtistName\n"
            "FROM artists AS ar\n"
            "WHERE EXISTS (SELECT 1 FROM albums AS al\n"
            "              WHERE al.ArtistId = ar.ArtistId)\n"
            "  AND NOT EXISTS (\n"
            "      SELECT 1\n"
            "      FROM albums AS al\n"
            "      JOIN tracks AS t ON t.AlbumId = al.AlbumId\n"
            "      JOIN invoice_items AS ii ON ii.TrackId = t.TrackId\n"
            "      WHERE al.ArtistId = ar.ArtistId)\n"
            "ORDER BY ArtistName, ar.ArtistId;"
        ),
        "position": 3,
        "expected_columns": ["ArtistId", "ArtistName"],
        "tables": ["artists", "albums", "tracks", "invoice_items"],
        "expected_rows": 39,
    },
    {
        "topic": "set-subqueries",
        "slug": "customers-above-country-average",
        "title": "Клиенты выше среднего по своей стране",
        "prompt": (
            "Выведите клиентов, чьи суммарные покупки больше средних суммарных "
            "покупок клиентов той же страны. Столбцы: CustomerId, CustomerName, "
            "Country, TotalSpent (округлить до двух знаков). Сортировка: Country, "
            "TotalSpent по убыванию, CustomerId."
        ),
        "hint": (
            "Посчитайте сумму покупок каждого клиента в CTE, а затем сравните её "
            "с коррелированным подзапросом AVG(...) WHERE x.Country = s.Country. "
            "Сравнивайте неокруглённые значения."
        ),
        "starter": (
            "SELECT c.CustomerId, c.Country, SUM(i.Total) AS TotalSpent\n"
            "FROM customers AS c\nJOIN invoices AS i ON i.CustomerId = c.CustomerId\n"
            "GROUP BY c.CustomerId;"
        ),
        "solution": (
            "WITH spent AS (\n"
            "    SELECT c.CustomerId,\n"
            "           c.FirstName || ' ' || c.LastName AS CustomerName,\n"
            "           c.Country, SUM(i.Total) AS TotalSpent\n"
            "    FROM customers AS c\n"
            "    JOIN invoices AS i ON i.CustomerId = c.CustomerId\n"
            "    GROUP BY c.CustomerId\n"
            ")\n"
            "SELECT s.CustomerId, s.CustomerName, s.Country,\n"
            "       ROUND(s.TotalSpent, 2) AS TotalSpent\n"
            "FROM spent AS s\n"
            "WHERE s.TotalSpent > (SELECT AVG(x.TotalSpent) FROM spent AS x\n"
            "                      WHERE x.Country = s.Country)\n"
            "ORDER BY s.Country, s.TotalSpent DESC, s.CustomerId;"
        ),
        "position": 4,
        "expected_columns": ["CustomerId", "CustomerName", "Country", "TotalSpent"],
        "tables": ["customers", "invoices"],
        "expected_rows": 13,
    },
    {
        "topic": "set-subqueries",
        "slug": "genre-stats-derived-table",
        "title": "Статистика жанров через подзапрос в FROM",
        "prompt": (
            "Для жанров, в которых не меньше 50 треков, выведите число треков и "
            "среднюю длительность в минутах (два знака). Отбор сделайте во внешнем "
            "запросе по столбцу подзапроса, без HAVING. Столбцы: GenreName, "
            "TrackCount, AvgMinutes. Сортировка: AvgMinutes по убыванию, GenreName."
        ),
        "hint": (
            "Подзапрос в FROM — это «виртуальная таблица», ему обязательно нужен "
            "псевдоним: FROM (SELECT ... GROUP BY ...) AS stats WHERE TrackCount >= 50."
        ),
        "starter": (
            "SELECT g.Name, COUNT(*)\nFROM tracks AS t\n"
            "JOIN genres AS g ON g.GenreId = t.GenreId\nGROUP BY g.GenreId;"
        ),
        "solution": (
            "SELECT GenreName, TrackCount, AvgMinutes\n"
            "FROM (\n"
            "    SELECT g.Name AS GenreName,\n"
            "           COUNT(*) AS TrackCount,\n"
            "           ROUND(AVG(t.Milliseconds) / 60000.0, 2) AS AvgMinutes\n"
            "    FROM tracks AS t\n"
            "    JOIN genres AS g ON g.GenreId = t.GenreId\n"
            "    GROUP BY g.GenreId\n"
            ") AS stats\n"
            "WHERE TrackCount >= 50\n"
            "ORDER BY AvgMinutes DESC, GenreName;"
        ),
        "position": 5,
        "expected_columns": ["GenreName", "TrackCount", "AvgMinutes"],
        "tables": ["tracks", "genres"],
        "expected_rows": 11,
    },
    # --------------------------------------------------------------- functions
    {
        "topic": "functions",
        "slug": "customer-short-names",
        "title": "Фамилия и инициал",
        "prompt": (
            "Для клиентов из Германии и Франции соберите строку вида «Фамилия И.» "
            "(фамилия, пробел, первая буква имени и точка). Столбцы: CustomerId, "
            "ShortName, Country. Сортировка: ShortName, затем CustomerId."
        ),
        "hint": (
            "В SQLite строки склеиваются оператором || (аналог CONCAT), а первая "
            "буква берётся через substr(FirstName, 1, 1) — аналог LEFT(..., 1)."
        ),
        "starter": (
            "SELECT CustomerId, FirstName, LastName, Country\nFROM customers\n"
            "WHERE Country IN ('Germany', 'France');"
        ),
        "solution": (
            "SELECT CustomerId,\n"
            "       LastName || ' ' || substr(FirstName, 1, 1) || '.' AS ShortName,\n"
            "       Country\n"
            "FROM customers\n"
            "WHERE Country IN ('Germany', 'France')\n"
            "ORDER BY ShortName, CustomerId;"
        ),
        "position": 1,
        "expected_columns": ["CustomerId", "ShortName", "Country"],
        "tables": ["customers"],
        "expected_rows": 9,
    },
    {
        "topic": "functions",
        "slug": "phone-digits",
        "title": "Нормализация телефонов (REPLACE и LENGTH)",
        "prompt": (
            "Для клиентов из USA оставьте в номере телефона только цифры: удалите "
            "пробелы, скобки, дефисы и знак +. Посчитайте число цифр. Столбцы: "
            "CustomerId, Phone, PhoneDigits, DigitCount. Сортировка: CustomerId."
        ),
        "hint": (
            "REPLACE заменяет все вхождения подстроки; вложите несколько вызовов "
            "друг в друга: replace(replace(Phone, ' ', ''), '(', '') и так далее."
        ),
        "starter": "SELECT CustomerId, Phone\nFROM customers\nWHERE Country = 'USA';",
        "solution": (
            "SELECT CustomerId, Phone,\n"
            "       replace(replace(replace(replace(replace(Phone,\n"
            "           ' ', ''), '(', ''), ')', ''), '-', ''), '+', '') AS PhoneDigits,\n"
            "       length(replace(replace(replace(replace(replace(Phone,\n"
            "           ' ', ''), '(', ''), ')', ''), '-', ''), '+', '')) AS DigitCount\n"
            "FROM customers\n"
            "WHERE Country = 'USA'\n"
            "ORDER BY CustomerId;"
        ),
        "position": 2,
        "expected_columns": ["CustomerId", "Phone", "PhoneDigits", "DigitCount"],
        "tables": ["customers"],
        "expected_rows": 13,
    },
    {
        "topic": "functions",
        "slug": "invoice-rounding",
        "title": "Округление сумм: ROUND, CEIL и FLOOR",
        "prompt": (
            "Для счетов из Германии за 2012–2013 годы выведите сумму, её округление "
            "вверх и вниз до целого и сумму со скидкой 15 %, округлённую до двух "
            "знаков. Столбцы: InvoiceId, BillingCity, Total, RoundedUp, RoundedDown, "
            "DiscountedTotal. Сортировка: InvoiceId."
        ),
        "hint": (
            "CEIL округляет вверх, FLOOR — вниз, ROUND(x, 2) — до двух знаков. "
            "Скидка 15 % — это умножение на 0.85. Период: >= '2012-01-01' и < '2014-01-01'."
        ),
        "starter": (
            "SELECT InvoiceId, BillingCity, Total\nFROM invoices\n"
            "WHERE BillingCountry = 'Germany';"
        ),
        "solution": (
            "SELECT InvoiceId, BillingCity, Total,\n"
            "       CEIL(Total) AS RoundedUp,\n"
            "       FLOOR(Total) AS RoundedDown,\n"
            "       ROUND(Total * 0.85, 2) AS DiscountedTotal\n"
            "FROM invoices\n"
            "WHERE BillingCountry = 'Germany'\n"
            "  AND InvoiceDate >= '2012-01-01'\n"
            "  AND InvoiceDate < '2014-01-01'\n"
            "ORDER BY InvoiceId;"
        ),
        "position": 3,
        "expected_columns": [
            "InvoiceId", "BillingCity", "Total",
            "RoundedUp", "RoundedDown", "DiscountedTotal",
        ],
        "tables": ["invoices"],
        "expected_rows": 7,
    },
    {
        "topic": "functions",
        "slug": "tracks-page-three",
        "title": "Пагинация: третья страница каталога",
        "prompt": (
            "Каталог треков показывается страницами по 10 записей, отсортированных "
            "по названию (при равных названиях — по TrackId). Выведите третью "
            "страницу. Столбцы: TrackId, TrackName."
        ),
        "hint": (
            "LIMIT n OFFSET m выводит n строк, пропустив первые m. Для третьей "
            "страницы пропустите две первые: OFFSET 20."
        ),
        "starter": "SELECT TrackId, Name AS TrackName\nFROM tracks\nLIMIT 10;",
        "solution": (
            "SELECT TrackId, Name AS TrackName\n"
            "FROM tracks\n"
            "ORDER BY Name, TrackId\n"
            "LIMIT 10 OFFSET 20;"
        ),
        "position": 4,
        "expected_columns": ["TrackId", "TrackName"],
        "tables": ["tracks"],
        "expected_rows": 10,
    },
    {
        "topic": "functions",
        "slug": "track-length-categories",
        "title": "Категории длительности (CASE)",
        "prompt": (
            "Разделите треки на категории: «Короткий» — меньше 3 минут "
            "(180000 мс), «Средний» — от 3 до 6 минут включительно, «Длинный» — "
            "больше 6 минут. Для каждой категории выведите число треков и среднюю "
            "длительность в минутах (два знака). Столбцы: LengthCategory, "
            "TrackCount, AvgMinutes. Сортировка: от коротких к длинным."
        ),
        "hint": (
            "CASE WHEN ... THEN ... ELSE ... END вычисляет категорию, по ней "
            "группируйте. Для нужного порядка сортируйте по MIN(Milliseconds)."
        ),
        "starter": "SELECT TrackId, Name, Milliseconds\nFROM tracks\nLIMIT 20;",
        "solution": (
            "SELECT CASE\n"
            "           WHEN Milliseconds < 180000 THEN 'Короткий'\n"
            "           WHEN Milliseconds <= 360000 THEN 'Средний'\n"
            "           ELSE 'Длинный'\n"
            "       END AS LengthCategory,\n"
            "       COUNT(*) AS TrackCount,\n"
            "       ROUND(AVG(Milliseconds) / 60000.0, 2) AS AvgMinutes\n"
            "FROM tracks\n"
            "GROUP BY LengthCategory\n"
            "ORDER BY MIN(Milliseconds);"
        ),
        "position": 5,
        "expected_columns": ["LengthCategory", "TrackCount", "AvgMinutes"],
        "tables": ["tracks"],
        "expected_rows": 3,
    },
    # ------------------------------------------------------------------ modify
    {
        "topic": "modify",
        "slug": "insert-genre",
        "kind": "modify",
        "title": "Добавить жанр (INSERT)",
        "prompt": (
            "Добавьте в таблицу genres новый жанр с названием Synthwave. "
            "Значение GenreId не указывайте — оно должно сгенерироваться "
            "автоматически. Проверка покажет жанры с GenreId больше 20."
        ),
        "hint": (
            "Перечислите в INSERT только нужные столбцы: "
            "INSERT INTO genres (Name) VALUES ('...'); Текст — в одинарных кавычках."
        ),
        "starter": "-- Изменения выполняются на временной копии базы\n",
        "solution": "INSERT INTO genres (Name)\nVALUES ('Synthwave');",
        "check": (
            "SELECT GenreId, Name FROM genres WHERE GenreId > 20 ORDER BY GenreId"
        ),
        "position": 1,
        "expected_columns": ["GenreId", "Name"],
        "tables": ["genres"],
        "expected_rows": 6,
    },
    {
        "topic": "modify",
        "slug": "insert-many-playlists",
        "kind": "modify",
        "title": "Массовая вставка плейлистов",
        "prompt": (
            "Одной командой INSERT добавьте три плейлиста: «Утро», «День» и "
            "«Вечер» (именно в этом порядке). PlaylistId не указывайте. Проверка "
            "покажет плейлисты с PlaylistId больше 18."
        ),
        "hint": (
            "После VALUES перечислите наборы значений через запятую: "
            "VALUES ('Утро'), ('День'), ('Вечер');"
        ),
        "starter": "-- Изменения выполняются на временной копии базы\n",
        "solution": (
            "INSERT INTO playlists (Name)\n"
            "VALUES ('Утро'), ('День'), ('Вечер');"
        ),
        "check": (
            "SELECT PlaylistId, Name FROM playlists WHERE PlaylistId > 18 "
            "ORDER BY PlaylistId"
        ),
        "position": 2,
        "expected_columns": ["PlaylistId", "Name"],
        "tables": ["playlists"],
        "expected_rows": 3,
    },
    {
        "topic": "modify",
        "slug": "create-reviews-table",
        "kind": "modify",
        "title": "Создать таблицу отзывов (CREATE TABLE)",
        "prompt": (
            "Создайте таблицу track_reviews со столбцами: review_id — INTEGER, "
            "первичный ключ; track_id — INTEGER, обязательный, ссылается на "
            "tracks(TrackId); rating — INTEGER, обязательный, допускает значения "
            "от 1 до 5; comment — TEXT, необязательный. Проверка сравнит имена, "
            "типы, NOT NULL и первичный ключ столбцов."
        ),
        "hint": (
            "Ограничения пишутся после типа: NOT NULL, PRIMARY KEY, "
            "REFERENCES tracks(TrackId), CHECK (rating BETWEEN 1 AND 5). "
            "Добавьте IF NOT EXISTS, чтобы команда была идемпотентной."
        ),
        "starter": "CREATE TABLE IF NOT EXISTS track_reviews (\n    \n);",
        "solution": (
            "CREATE TABLE IF NOT EXISTS track_reviews (\n"
            "    review_id INTEGER PRIMARY KEY,\n"
            "    track_id  INTEGER NOT NULL REFERENCES tracks(TrackId),\n"
            "    rating    INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),\n"
            "    comment   TEXT\n"
            ");"
        ),
        "check": (
            "SELECT name AS ColumnName, upper(type) AS ColumnType,\n"
            "       \"notnull\" AS IsNotNull, pk AS PrimaryKey\n"
            "FROM pragma_table_info('track_reviews') ORDER BY cid"
        ),
        "position": 3,
        "expected_columns": ["ColumnName", "ColumnType", "IsNotNull", "PrimaryKey"],
        "tables": ["tracks"],
        "expected_rows": 4,
    },
    {
        "topic": "modify",
        "slug": "alter-add-age",
        "kind": "modify",
        "title": "Новый столбец и его заполнение (ALTER + UPDATE)",
        "prompt": (
            "Добавьте в таблицу employees столбец Age типа INTEGER и заполните его "
            "числом полных лет каждого сотрудника на дату 2026-12-01. Проверка "
            "покажет EmployeeId, LastName и Age всех сотрудников."
        ),
        "hint": (
            "Аналог TIMESTAMPDIFF(YEAR, ...) из MariaDB: разница годов минус 1, "
            "если день рождения в этом году ещё не наступил: "
            "(strftime('%Y', '2026-12-01') - strftime('%Y', BirthDate)) - "
            "(strftime('%m-%d', '2026-12-01') < strftime('%m-%d', BirthDate))."
        ),
        "starter": "ALTER TABLE employees ADD COLUMN Age INTEGER;\n",
        "solution": (
            "ALTER TABLE employees ADD COLUMN Age INTEGER;\n"
            "UPDATE employees\n"
            "SET Age = (strftime('%Y', '2026-12-01') - strftime('%Y', BirthDate))\n"
            "        - (strftime('%m-%d', '2026-12-01') < strftime('%m-%d', BirthDate));"
        ),
        "check": "SELECT EmployeeId, LastName, Age FROM employees ORDER BY EmployeeId",
        "position": 4,
        "expected_columns": ["EmployeeId", "LastName", "Age"],
        "tables": ["employees"],
        "expected_rows": 8,
    },
    {
        "topic": "modify",
        "slug": "update-jazz-prices",
        "kind": "modify",
        "title": "Повысить цены на джаз (UPDATE с подзапросом)",
        "prompt": (
            "Повысьте на 10 % цену всех треков жанра Jazz, округлив новую цену до "
            "двух знаков. Цены остальных жанров меняться не должны. Проверка "
            "покажет для каждого жанра число треков и сумму цен."
        ),
        "hint": (
            "UPDATE без WHERE меняет все строки! Ограничьте изменение условием "
            "GenreId = (SELECT GenreId FROM genres WHERE Name = 'Jazz')."
        ),
        "starter": "UPDATE tracks\nSET UnitPrice = UnitPrice\nWHERE 1 = 0;",
        "solution": (
            "UPDATE tracks\n"
            "SET UnitPrice = ROUND(UnitPrice * 1.10, 2)\n"
            "WHERE GenreId = (SELECT GenreId FROM genres WHERE Name = 'Jazz');"
        ),
        "check": (
            "SELECT g.Name AS GenreName, COUNT(*) AS TrackCount,\n"
            "       ROUND(SUM(t.UnitPrice), 2) AS PriceSum\n"
            "FROM tracks AS t JOIN genres AS g ON g.GenreId = t.GenreId\n"
            "GROUP BY g.GenreId ORDER BY g.GenreId"
        ),
        "position": 5,
        "expected_columns": ["GenreName", "TrackCount", "PriceSum"],
        "tables": ["tracks", "genres"],
        "expected_rows": 25,
    },
    {
        "topic": "modify",
        "slug": "delete-tv-show-links",
        "kind": "modify",
        "title": "Очистить плейлисты TV Shows (DELETE)",
        "prompt": (
            "Удалите из playlist_track все строки, которые относятся к "
            "плейлистам с названием TV Shows (таких плейлистов несколько). Сами "
            "плейлисты не удаляйте. Проверка покажет число треков в каждом плейлисте."
        ),
        "hint": (
            "Подзапрос может вернуть несколько PlaylistId, поэтому используйте IN, "
            "а не =: DELETE FROM playlist_track WHERE PlaylistId IN (SELECT ...)."
        ),
        "starter": "SELECT PlaylistId, Name\nFROM playlists;",
        "solution": (
            "DELETE FROM playlist_track\n"
            "WHERE PlaylistId IN (\n"
            "    SELECT PlaylistId FROM playlists WHERE Name = 'TV Shows'\n"
            ");"
        ),
        "check": (
            "SELECT p.PlaylistId, p.Name, COUNT(pt.TrackId) AS TrackCount\n"
            "FROM playlists AS p\n"
            "LEFT JOIN playlist_track AS pt ON pt.PlaylistId = p.PlaylistId\n"
            "GROUP BY p.PlaylistId ORDER BY p.PlaylistId"
        ),
        "position": 6,
        "expected_columns": ["PlaylistId", "Name", "TrackCount"],
        "tables": ["playlists", "playlist_track"],
        "expected_rows": 18,
    },
    {
        "topic": "modify",
        "slug": "insert-select-top-customers",
        "kind": "modify",
        "title": "Архив лучших клиентов (INSERT … SELECT)",
        "prompt": (
            "Создайте таблицу top_customers (CustomerId INTEGER PRIMARY KEY, "
            "FullName TEXT NOT NULL, TotalSpent REAL NOT NULL) и одной командой "
            "INSERT … SELECT скопируйте в неё клиентов, потративших не меньше 45. "
            "FullName — имя и фамилия через пробел, TotalSpent — сумма, округлённая "
            "до двух знаков. Проверка покажет содержимое таблицы."
        ),
        "hint": (
            "Сначала CREATE TABLE, затем INSERT INTO top_customers (...) SELECT ... "
            "FROM customers JOIN invoices ... GROUP BY ... HAVING SUM(Total) >= 45."
        ),
        "starter": (
            "CREATE TABLE top_customers (\n"
            "    CustomerId INTEGER PRIMARY KEY,\n"
            "    FullName   TEXT NOT NULL,\n"
            "    TotalSpent REAL NOT NULL\n"
            ");\n"
        ),
        "solution": (
            "CREATE TABLE top_customers (\n"
            "    CustomerId INTEGER PRIMARY KEY,\n"
            "    FullName   TEXT NOT NULL,\n"
            "    TotalSpent REAL NOT NULL\n"
            ");\n"
            "INSERT INTO top_customers (CustomerId, FullName, TotalSpent)\n"
            "SELECT c.CustomerId, c.FirstName || ' ' || c.LastName,\n"
            "       ROUND(SUM(i.Total), 2)\n"
            "FROM customers AS c\n"
            "JOIN invoices AS i ON i.CustomerId = c.CustomerId\n"
            "GROUP BY c.CustomerId\n"
            "HAVING SUM(i.Total) >= 45;"
        ),
        "check": (
            "SELECT CustomerId, FullName, TotalSpent FROM top_customers "
            "ORDER BY CustomerId"
        ),
        "position": 7,
        "expected_columns": ["CustomerId", "FullName", "TotalSpent"],
        "tables": ["customers", "invoices"],
        "expected_rows": 5,
    },
]
