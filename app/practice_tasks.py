"""Дополнительные темы на базах Chinook и Sakila: условия и пропуски,
оконные функции, рекурсия и проектирование, плюс простые задания
для разгона в «Основах SELECT». Задания с kind = "modify" выполняются
на временной копии базы в памяти."""

PRACTICE_TOPICS = [
    ('conditions', 'Условия и пропуски', 'CASE и условная агрегация, COALESCE, анти-соединение через LEFT JOIN, EXCEPT и INTERSECT.', 9),
    ('windows', 'Оконные функции', 'RANK и DENSE_RANK, NTILE, LAG и LEAD, доля от итога — расчёты без схлопывания строк.', 10),
    ('recursion', 'Рекурсия и иерархии', 'WITH RECURSIVE: цепочка подчинения сотрудников, пути в дереве и календарь без пропусков.', 11),
    ('design', 'Проектирование (песочница)', 'CREATE TABLE с ключами и ограничениями, представления, индексы и UPSERT на копии базы.', 12),
    ('sakila-conditions', 'Условия и пропуски', 'CASE, COALESCE для невозвращённых дисков, сводная таблица по магазинам, INTERSECT.', 1009),
    ('sakila-windows', 'Оконные функции', 'DENSE_RANK категорий, LAG по месяцам и первая аренда каждого клиента.', 1010),
    ('sakila-recursion', 'Рекурсия и иерархии', 'Рекурсивные CTE для календаря и сетки значений: нули там, где данных нет.', 1011),
    ('sakila-design', 'Проектирование (песочница)', 'Таблица со составным ключом, представление и индекс на копии Sakila.', 1012),
]

PRACTICE_TASKS = [
    {
        'topic': 'basics',
        'slug': 'genres-alphabet',
        'title': 'Жанры по алфавиту',
        'prompt': (
            'Выведите все жанры. Столбцы: GenreId, Name. Сортировка: Name по возрастанию.'
        ),
        'hint': (
            'Самый простой запрос: SELECT нужные столбцы FROM таблица ORDER BY столбец.'
        ),
        'starter': '',
        'solution': (
            'SELECT GenreId, Name\n'
            'FROM genres\n'
            'ORDER BY Name;'
        ),
        'position': 7,
        'expected_columns': ['GenreId', 'Name'],
        'tables': ['genres'],
        'expected_rows': 25,
    },
    {
        'topic': 'basics',
        'slug': 'short-tracks',
        'title': 'Треки короче минуты',
        'prompt': (
            'Найдите треки короче одной минуты (Milliseconds < 60000). Столбцы: TrackId, '
            'Name, Milliseconds. Сортировка: Milliseconds по возрастанию, затем TrackId.'
        ),
        'hint': 'Одна минута — это 60 000 миллисекунд. Условие пишется в WHERE.',
        'starter': '',
        'solution': (
            'SELECT TrackId, Name, Milliseconds\n'
            'FROM tracks\n'
            'WHERE Milliseconds < 60000\n'
            'ORDER BY Milliseconds, TrackId;'
        ),
        'position': 8,
        'expected_columns': ['TrackId', 'Name', 'Milliseconds'],
        'tables': ['tracks'],
        'expected_rows': 27,
    },
    {
        'topic': 'basics',
        'slug': 'customer-countries-distinct',
        'title': 'Страны клиентов без повторов',
        'prompt': (
            'Выведите список стран, в которых есть клиенты, без повторов. Столбец: '
            'Country. Сортировка: Country по возрастанию.'
        ),
        'hint': 'Повторяющиеся строки убирает DISTINCT сразу после SELECT.',
        'starter': '',
        'solution': (
            'SELECT DISTINCT Country\n'
            'FROM customers\n'
            'ORDER BY Country;'
        ),
        'position': 9,
        'expected_columns': ['Country'],
        'tables': ['customers'],
        'expected_rows': 24,
    },
    {
        'topic': 'conditions',
        'slug': 'invoice-size-labels',
        'title': 'Мелкие, средние и крупные счета',
        'prompt': (
            "Разделите счета на группы по сумме Total: меньше 2 — 'мелкий', от 2 до 10 "
            "(не включая 10) — 'средний', 10 и больше — 'крупный'. Для каждой группы "
            'посчитайте число счетов и выручку. Столбцы: SizeLabel, Invoices, Revenue '
            '(округлить до 2 знаков). Сортировка: Invoices по убыванию.'
        ),
        'hint': (
            "Метка считается через CASE WHEN Total < 2 THEN 'мелкий' WHEN Total < 10 "
            "THEN 'средний' ELSE 'крупный' END. Группируйте по этому выражению (можно по "
            'псевдониму).'
        ),
        'starter': '',
        'solution': (
            'SELECT CASE\n'
            "         WHEN Total < 2 THEN 'мелкий'\n"
            "         WHEN Total < 10 THEN 'средний'\n"
            "         ELSE 'крупный'\n"
            '       END AS SizeLabel,\n'
            '       COUNT(*) AS Invoices,\n'
            '       ROUND(SUM(Total), 2) AS Revenue\n'
            'FROM invoices\n'
            'GROUP BY SizeLabel\n'
            'ORDER BY Invoices DESC;'
        ),
        'position': 1,
        'expected_columns': ['SizeLabel', 'Invoices', 'Revenue'],
        'tables': ['invoices'],
        'expected_rows': 3,
    },
    {
        'topic': 'conditions',
        'slug': 'company-or-private',
        'title': 'Компания или частное лицо',
        'prompt': (
            'Для клиентов из США выведите название компании, а если его нет — текст '
            "'Частное лицо'. Столбцы: CustomerId, FirstName, LastName, CompanyName. "
            'Сортировка: CustomerId.'
        ),
        'hint': (
            "COALESCE(Company, 'Частное лицо') возвращает первое значение, которое не "
            'NULL.'
        ),
        'starter': '',
        'solution': (
            'SELECT CustomerId, FirstName, LastName,\n'
            "       COALESCE(Company, 'Частное лицо') AS CompanyName\n"
            'FROM customers\n'
            "WHERE Country = 'USA'\n"
            'ORDER BY CustomerId;'
        ),
        'position': 2,
        'expected_columns': ['CustomerId', 'FirstName', 'LastName', 'CompanyName'],
        'tables': ['customers'],
        'expected_rows': 13,
    },
    {
        'topic': 'conditions',
        'slug': 'genre-audio-video-pivot',
        'title': 'Аудио и видео по жанрам',
        'prompt': (
            'Постройте сводную таблицу: для каждого жанра число аудиотреков и число '
            'видео. Видео — треки с MediaTypeId = 3 (Protected MPEG-4 video file), '
            'остальные считаются аудио. Столбцы: GenreName, AudioTracks, VideoTracks. '
            'Сортировка: GenreName.'
        ),
        'hint': (
            'Условная агрегация: SUM(CASE WHEN t.MediaTypeId = 3 THEN 1 ELSE 0 END) '
            'считает только видео. Для аудио поменяйте 1 и 0 местами.'
        ),
        'starter': '',
        'solution': (
            'SELECT g.Name AS GenreName,\n'
            '       SUM(CASE WHEN t.MediaTypeId = 3 THEN 0 ELSE 1 END) AS AudioTracks,\n'
            '       SUM(CASE WHEN t.MediaTypeId = 3 THEN 1 ELSE 0 END) AS VideoTracks\n'
            'FROM genres AS g\n'
            'JOIN tracks AS t ON t.GenreId = g.GenreId\n'
            'GROUP BY g.GenreId, g.Name\n'
            'ORDER BY GenreName;'
        ),
        'position': 3,
        'expected_columns': ['GenreName', 'AudioTracks', 'VideoTracks'],
        'tables': ['genres', 'tracks', 'media_types'],
        'expected_rows': 25,
    },
    {
        'topic': 'conditions',
        'slug': 'artists-without-albums',
        'title': 'Исполнители без альбомов',
        'prompt': (
            'Найдите исполнителей, у которых нет ни одного альбома. Используйте LEFT '
            'JOIN и проверку на NULL. Столбцы: ArtistId, Name. Сортировка: Name, затем '
            'ArtistId.'
        ),
        'hint': (
            'После LEFT JOIN у исполнителя без альбомов все столбцы albums равны NULL: '
            'WHERE al.AlbumId IS NULL.'
        ),
        'starter': '',
        'solution': (
            'SELECT ar.ArtistId, ar.Name\n'
            'FROM artists AS ar\n'
            'LEFT JOIN albums AS al ON al.ArtistId = ar.ArtistId\n'
            'WHERE al.AlbumId IS NULL\n'
            'ORDER BY ar.Name, ar.ArtistId;'
        ),
        'position': 4,
        'expected_columns': ['ArtistId', 'Name'],
        'tables': ['artists', 'albums'],
        'expected_rows': 71,
    },
    {
        'topic': 'conditions',
        'slug': 'countries-silent-2013',
        'title': 'Страны без покупок в 2013 году',
        'prompt': (
            'Найдите страны, где есть клиенты, но не было ни одного счёта в 2013 году. '
            'Используйте EXCEPT. Столбец: Country. Сортировка: Country.'
        ),
        'hint': (
            'Первый запрос — страны клиентов, второй — BillingCountry счетов 2013 года '
            "(InvoiceDate >= '2013-01-01' AND InvoiceDate < '2014-01-01'). EXCEPT "
            'оставит строки первого, которых нет во втором.'
        ),
        'starter': '',
        'solution': (
            'SELECT Country FROM customers\n'
            'EXCEPT\n'
            'SELECT BillingCountry FROM invoices\n'
            "WHERE InvoiceDate >= '2013-01-01' AND InvoiceDate < '2014-01-01'\n"
            'ORDER BY Country;'
        ),
        'position': 5,
        'expected_columns': ['Country'],
        'tables': ['customers', 'invoices'],
        'expected_rows': 3,
    },
    {
        'topic': 'windows',
        'slug': 'genre-revenue-rank',
        'title': 'Рейтинг жанров по выручке',
        'prompt': (
            'Посчитайте выручку каждого жанра (UnitPrice * Quantity) и место жанра в '
            'рейтинге через RANK(). Столбцы: GenreName, Revenue (округлить до 2 знаков), '
            'RevenueRank. Сортировка: RevenueRank, затем GenreName.'
        ),
        'hint': (
            'Сначала соберите выручку в CTE, затем RANK() OVER (ORDER BY Revenue DESC). '
            'Оконная функция не схлопывает строки, в отличие от GROUP BY.'
        ),
        'starter': '',
        'solution': (
            'WITH rev AS (\n'
            '    SELECT g.Name AS GenreName, SUM(ii.UnitPrice * ii.Quantity) AS Revenue\n'
            '    FROM invoice_items AS ii\n'
            '    JOIN tracks AS t ON t.TrackId = ii.TrackId\n'
            '    JOIN genres AS g ON g.GenreId = t.GenreId\n'
            '    GROUP BY g.GenreId, g.Name\n'
            ')\n'
            'SELECT GenreName, ROUND(Revenue, 2) AS Revenue,\n'
            '       RANK() OVER (ORDER BY Revenue DESC) AS RevenueRank\n'
            'FROM rev\n'
            'ORDER BY RevenueRank, GenreName;'
        ),
        'position': 1,
        'expected_columns': ['GenreName', 'Revenue', 'RevenueRank'],
        'tables': ['invoice_items', 'tracks', 'genres'],
        'expected_rows': 24,
    },
    {
        'topic': 'windows',
        'slug': 'customer-invoice-lag',
        'title': 'Изменение суммы счёта (LAG)',
        'prompt': (
            'Для клиента с CustomerId = 2 выведите все счета по порядку и сравните '
            'каждый с предыдущим. Столбцы: InvoiceId, InvoiceDay (дата без времени), '
            'Total, PrevTotal (сумма предыдущего счёта, у первого — NULL), Diff (Total − '
            'PrevTotal, округлить до 2 знаков). Сортировка: InvoiceDate, затем InvoiceId.'
        ),
        'hint': (
            'LAG(Total) OVER (ORDER BY InvoiceDate, InvoiceId) берёт значение из '
            'предыдущей строки окна. Дату без времени даёт date(InvoiceDate).'
        ),
        'starter': '',
        'solution': (
            'SELECT InvoiceId, date(InvoiceDate) AS InvoiceDay, Total,\n'
            '       LAG(Total) OVER (ORDER BY InvoiceDate, InvoiceId) AS PrevTotal,\n'
            '       ROUND(Total - LAG(Total) OVER (ORDER BY InvoiceDate, InvoiceId), 2) '
            'AS Diff\n'
            'FROM invoices\n'
            'WHERE CustomerId = 2\n'
            'ORDER BY InvoiceDate, InvoiceId;'
        ),
        'position': 2,
        'expected_columns': ['InvoiceId', 'InvoiceDay', 'Total', 'PrevTotal', 'Diff'],
        'tables': ['invoices'],
        'expected_rows': 7,
    },
    {
        'topic': 'windows',
        'slug': 'country-revenue-share',
        'title': 'Доля страны в выручке',
        'prompt': (
            'Посчитайте выручку по странам (BillingCountry) и долю каждой страны от '
            'общей выручки в процентах. Столбцы: Country, Revenue (2 знака), SharePct (2 '
            'знака). Сортировка: Revenue по убыванию, затем Country.'
        ),
        'hint': (
            'Общая сумма по всем строкам — SUM(Revenue) OVER () с пустым окном. Делите '
            'на неё и умножайте на 100.0.'
        ),
        'starter': '',
        'solution': (
            'WITH rev AS (\n'
            '    SELECT BillingCountry AS Country, SUM(Total) AS Revenue\n'
            '    FROM invoices\n'
            '    GROUP BY BillingCountry\n'
            ')\n'
            'SELECT Country, ROUND(Revenue, 2) AS Revenue,\n'
            '       ROUND(100.0 * Revenue / SUM(Revenue) OVER (), 2) AS SharePct\n'
            'FROM rev\n'
            'ORDER BY Revenue DESC, Country;'
        ),
        'position': 3,
        'expected_columns': ['Country', 'Revenue', 'SharePct'],
        'tables': ['invoices'],
        'expected_rows': 24,
    },
    {
        'topic': 'windows',
        'slug': 'customer-spend-quartiles',
        'title': 'Квартили клиентов по тратам',
        'prompt': (
            'Разбейте клиентов на 4 группы по сумме покупок: в первой — те, кто потратил '
            'больше всех. Столбцы: CustomerId, Spent (2 знака), Quartile. Порядок внутри '
            'окна и в результате: сумма по убыванию, затем CustomerId.'
        ),
        'hint': (
            'NTILE(4) OVER (ORDER BY Spent DESC, CustomerId) делит упорядоченные строки '
            'на 4 примерно равные части.'
        ),
        'starter': '',
        'solution': (
            'WITH spent AS (\n'
            '    SELECT CustomerId, SUM(Total) AS Spent\n'
            '    FROM invoices\n'
            '    GROUP BY CustomerId\n'
            ')\n'
            'SELECT CustomerId, ROUND(Spent, 2) AS Spent,\n'
            '       NTILE(4) OVER (ORDER BY Spent DESC, CustomerId) AS Quartile\n'
            'FROM spent\n'
            'ORDER BY Spent DESC, CustomerId;'
        ),
        'position': 4,
        'expected_columns': ['CustomerId', 'Spent', 'Quartile'],
        'tables': ['invoices'],
        'expected_rows': 59,
    },
    {
        'topic': 'recursion',
        'slug': 'employee-levels',
        'title': 'Уровни подчинения',
        'prompt': (
            'С помощью рекурсивного CTE постройте иерархию сотрудников: у руководителя '
            'без начальника (ReportsTo IS NULL) уровень 0, у его подчинённых — 1 и так '
            'далее. Столбцы: EmployeeId, FullName (имя и фамилия через пробел), Level. '
            'Сортировка: Level, затем EmployeeId.'
        ),
        'hint': (
            'WITH RECURSIVE chain AS (стартовая строка UNION ALL SELECT … FROM employees '
            'AS e JOIN chain AS c ON e.ReportsTo = c.EmployeeId). В рекурсивной части '
            'уровень равен c.Level + 1.'
        ),
        'starter': '',
        'solution': (
            'WITH RECURSIVE chain(EmployeeId, FullName, Level) AS (\n'
            "    SELECT EmployeeId, FirstName || ' ' || LastName, 0\n"
            '    FROM employees\n'
            '    WHERE ReportsTo IS NULL\n'
            '    UNION ALL\n'
            "    SELECT e.EmployeeId, e.FirstName || ' ' || e.LastName, c.Level + 1\n"
            '    FROM employees AS e\n'
            '    JOIN chain AS c ON e.ReportsTo = c.EmployeeId\n'
            ')\n'
            'SELECT EmployeeId, FullName, Level\n'
            'FROM chain\n'
            'ORDER BY Level, EmployeeId;'
        ),
        'position': 1,
        'expected_columns': ['EmployeeId', 'FullName', 'Level'],
        'tables': ['employees'],
        'expected_rows': 8,
    },
    {
        'topic': 'recursion',
        'slug': 'employee-paths',
        'title': 'Путь до руководителя',
        'prompt': (
            'Для каждого сотрудника постройте путь от главного руководителя: фамилии '
            "через ' > ', например 'Adams > Edwards > Peacock'. Столбцы: EmployeeId, "
            'Path. Сортировка: EmployeeId.'
        ),
        'hint': (
            'Стартовая строка — фамилия руководителя без начальника. В рекурсивной части '
            "дописывайте: p.Path || ' > ' || e.LastName."
        ),
        'starter': '',
        'solution': (
            'WITH RECURSIVE paths(EmployeeId, Path) AS (\n'
            '    SELECT EmployeeId, LastName\n'
            '    FROM employees\n'
            '    WHERE ReportsTo IS NULL\n'
            '    UNION ALL\n'
            "    SELECT e.EmployeeId, p.Path || ' > ' || e.LastName\n"
            '    FROM employees AS e\n'
            '    JOIN paths AS p ON e.ReportsTo = p.EmployeeId\n'
            ')\n'
            'SELECT EmployeeId, Path\n'
            'FROM paths\n'
            'ORDER BY EmployeeId;'
        ),
        'position': 2,
        'expected_columns': ['EmployeeId', 'Path'],
        'tables': ['employees'],
        'expected_rows': 8,
    },
    {
        'topic': 'recursion',
        'slug': 'first-days-2010',
        'title': 'Календарь первых двух недель 2010',
        'prompt': (
            'Сгенерируйте все даты с 2010-01-01 по 2010-01-14 рекурсивным CTE и '
            'посчитайте счета за каждый день, включая дни без счетов (0). Столбцы: Day, '
            'Invoices. Сортировка: Day.'
        ),
        'hint': (
            "WITH RECURSIVE days(Day) AS (SELECT '2010-01-01' UNION ALL SELECT date(Day, "
            "'+1 day') FROM days WHERE Day < '2010-01-14'). Затем LEFT JOIN invoices ON "
            'date(InvoiceDate) = Day и COUNT(InvoiceId).'
        ),
        'starter': '',
        'solution': (
            'WITH RECURSIVE days(Day) AS (\n'
            "    SELECT '2010-01-01'\n"
            '    UNION ALL\n'
            "    SELECT date(Day, '+1 day') FROM days WHERE Day < '2010-01-14'\n"
            ')\n'
            'SELECT d.Day, COUNT(i.InvoiceId) AS Invoices\n'
            'FROM days AS d\n'
            'LEFT JOIN invoices AS i ON date(i.InvoiceDate) = d.Day\n'
            'GROUP BY d.Day\n'
            'ORDER BY d.Day;'
        ),
        'position': 3,
        'expected_columns': ['Day', 'Invoices'],
        'tables': ['invoices'],
        'expected_rows': 14,
    },
    {
        'topic': 'design',
        'slug': 'design-track-ratings',
        'kind': 'modify',
        'title': 'Таблица оценок с ограничениями',
        'prompt': (
            'Создайте таблицу track_ratings для оценок треков клиентами. Столбцы по '
            'порядку: CustomerId INTEGER NOT NULL — ссылка на customers(CustomerId); '
            'TrackId INTEGER NOT NULL — ссылка на tracks(TrackId); Rating INTEGER NOT '
            'NULL с проверкой CHECK, что оценка от 1 до 5; RatedAt TEXT NOT NULL со '
            'значением по умолчанию CURRENT_TIMESTAMP. Первичный ключ — пара '
            '(CustomerId, TrackId). Проверка покажет описание столбцов.'
        ),
        'hint': (
            'Составной ключ задаётся отдельной строкой: PRIMARY KEY (CustomerId, '
            'TrackId). Внешний ключ — REFERENCES customers(CustomerId) прямо в описании '
            'столбца, ограничение — CHECK (Rating BETWEEN 1 AND 5).'
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы Chinook\n'
        ),
        'solution': (
            'CREATE TABLE track_ratings (\n'
            '    CustomerId INTEGER NOT NULL REFERENCES customers(CustomerId),\n'
            '    TrackId    INTEGER NOT NULL REFERENCES tracks(TrackId),\n'
            '    Rating     INTEGER NOT NULL CHECK (Rating BETWEEN 1 AND 5),\n'
            '    RatedAt    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,\n'
            '    PRIMARY KEY (CustomerId, TrackId)\n'
            ');'
        ),
        'check': (
            'SELECT p.name AS column_name, upper(p.type) AS column_type, p."notnull" AS '
            'not_null, p.pk AS pk_position, upper(p.dflt_value) AS default_value, '
            '(SELECT f."table" FROM pragma_foreign_key_list(\'track_ratings\') AS f WHERE '
            'f."from" = p.name) AS references_table, (SELECT sql LIKE \'%CHECK%\' FROM '
            "sqlite_master WHERE name = 'track_ratings') AS has_check FROM "
            "pragma_table_info('track_ratings') AS p ORDER BY p.cid"
        ),
        'position': 1,
        'expected_columns': ['column_name', 'column_type', 'not_null', 'pk_position', 'default_value', 'references_table', 'has_check'],
        'tables': ['customers', 'tracks'],
        'expected_rows': 4,
    },
    {
        'topic': 'design',
        'slug': 'design-customer-revenue-view',
        'kind': 'modify',
        'title': 'Представление выручки клиентов',
        'prompt': (
            'Создайте представление (VIEW) customer_revenue со столбцами CustomerId и '
            'Revenue — сумма Total всех счетов клиента, округлённая до 2 знаков. '
            'Проверка покажет тип объекта и пятёрку клиентов с наибольшей выручкой.'
        ),
        'hint': (
            'CREATE VIEW имя AS SELECT … — представление хранит только текст запроса, '
            'данные считаются при каждом обращении.'
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы Chinook\n'
        ),
        'solution': (
            'CREATE VIEW customer_revenue AS\n'
            'SELECT CustomerId, ROUND(SUM(Total), 2) AS Revenue\n'
            'FROM invoices\n'
            'GROUP BY CustomerId;'
        ),
        'check': (
            "SELECT (SELECT type FROM sqlite_master WHERE name = 'customer_revenue') AS "
            'object_type, CustomerId, Revenue FROM customer_revenue ORDER BY Revenue '
            'DESC, CustomerId LIMIT 5'
        ),
        'position': 2,
        'expected_columns': ['object_type', 'CustomerId', 'Revenue'],
        'tables': ['invoices'],
        'expected_rows': 5,
    },
    {
        'topic': 'design',
        'slug': 'design-invoice-country-index',
        'kind': 'modify',
        'title': 'Индекс для поиска по стране',
        'prompt': (
            'Отчёты часто фильтруют счета по стране. Создайте индекс '
            'idx_invoices_country по столбцу BillingCountry таблицы invoices. Проверка '
            'покажет все индексы таблицы invoices, созданные командой CREATE INDEX.'
        ),
        'hint': (
            'CREATE INDEX имя ON таблица (столбец); Проверить план запроса можно '
            'командой EXPLAIN QUERY PLAN в консоли.'
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы Chinook\n'
        ),
        'solution': 'CREATE INDEX idx_invoices_country ON invoices (BillingCountry);',
        'check': (
            'SELECT il.name AS index_name, ii.name AS column_name, il."unique" AS '
            "is_unique FROM pragma_index_list('invoices') AS il, "
            "pragma_index_info(il.name) AS ii WHERE il.origin = 'c' ORDER BY il.name, "
            'ii.seqno'
        ),
        'position': 3,
        'expected_columns': ['index_name', 'column_name', 'is_unique'],
        'tables': ['invoices'],
        'expected_rows': 2,
    },
    {
        'topic': 'design',
        'slug': 'design-playlist-upsert',
        'kind': 'modify',
        'title': 'Добавить без дублей (ON CONFLICT)',
        'prompt': (
            'Добавьте все треки альбома с AlbumId = 1 в плейлист 17 (Heavy Metal '
            'Classic). Один из них там уже есть, а пара (PlaylistId, TrackId) — '
            'первичный ключ, поэтому обычный INSERT упадёт. Используйте INSERT … SELECT '
            '… ON CONFLICT DO NOTHING. Проверка покажет треки альбома в этом плейлисте.'
        ),
        'hint': (
            'INSERT INTO playlist_track (PlaylistId, TrackId) SELECT 17, TrackId FROM '
            'tracks WHERE AlbumId = 1 ON CONFLICT (PlaylistId, TrackId) DO NOTHING; — '
            'при INSERT … SELECT у SELECT должна быть часть WHERE.'
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы Chinook\n'
        ),
        'solution': (
            'INSERT INTO playlist_track (PlaylistId, TrackId)\n'
            'SELECT 17, TrackId\n'
            'FROM tracks\n'
            'WHERE AlbumId = 1\n'
            'ON CONFLICT (PlaylistId, TrackId) DO NOTHING;'
        ),
        'check': (
            'SELECT pt.PlaylistId, pt.TrackId FROM playlist_track AS pt JOIN tracks AS t '
            'ON t.TrackId = pt.TrackId WHERE pt.PlaylistId = 17 AND t.AlbumId = 1 ORDER '
            'BY pt.TrackId'
        ),
        'position': 4,
        'expected_columns': ['PlaylistId', 'TrackId'],
        'tables': ['playlist_track', 'tracks', 'playlists'],
        'expected_rows': 10,
    },
    {
        'topic': 'sakila-basics',
        'slug': 'sakila-short-films',
        'title': 'Короткие фильмы',
        'prompt': (
            'Выведите фильмы короче 50 минут. Столбцы: film_id, title, length. '
            'Сортировка: length по возрастанию, затем title.'
        ),
        'hint': 'Длительность в минутах хранится в столбце length.',
        'starter': '',
        'solution': (
            'SELECT film_id, title, length\n'
            'FROM film\n'
            'WHERE length < 50\n'
            'ORDER BY length, title;'
        ),
        'position': 5,
        'expected_columns': ['film_id', 'title', 'length'],
        'tables': ['film'],
        'expected_rows': 28,
    },
    {
        'topic': 'sakila-basics',
        'slug': 'sakila-ratings-list',
        'title': 'Возрастные рейтинги без повторов',
        'prompt': (
            'Выведите все возрастные рейтинги фильмов без повторов. Столбец: rating. '
            'Сортировка: rating.'
        ),
        'hint': 'DISTINCT убирает повторяющиеся значения.',
        'starter': '',
        'solution': (
            'SELECT DISTINCT rating\n'
            'FROM film\n'
            'ORDER BY rating;'
        ),
        'position': 6,
        'expected_columns': ['rating'],
        'tables': ['film'],
        'expected_rows': 5,
    },
    {
        'topic': 'sakila-basics',
        'slug': 'sakila-penelope',
        'title': 'Актёры по имени PENELOPE',
        'prompt': (
            'Найдите актёров с именем PENELOPE. Столбцы: actor_id, first_name, '
            'last_name. Сортировка: last_name, затем actor_id.'
        ),
        'hint': "Имена в Sakila записаны заглавными буквами: first_name = 'PENELOPE'.",
        'starter': '',
        'solution': (
            'SELECT actor_id, first_name, last_name\n'
            'FROM actor\n'
            "WHERE first_name = 'PENELOPE'\n"
            'ORDER BY last_name, actor_id;'
        ),
        'position': 7,
        'expected_columns': ['actor_id', 'first_name', 'last_name'],
        'tables': ['actor'],
        'expected_rows': 4,
    },
    {
        'topic': 'sakila-conditions',
        'slug': 'sakila-duration-labels',
        'title': 'Срок проката словами',
        'prompt': (
            'Разделите фильмы по сроку проката rental_duration: до 4 дней включительно — '
            "'короткий', ровно 5 — 'стандартный', больше 5 — 'долгий'. Посчитайте фильмы "
            'в каждой группе. Столбцы: duration_label, films. Сортировка: films по '
            'убыванию.'
        ),
        'hint': (
            "CASE WHEN rental_duration <= 4 THEN 'короткий' WHEN rental_duration = 5 "
            "THEN 'стандартный' ELSE 'долгий' END, затем GROUP BY по этому выражению."
        ),
        'starter': '',
        'solution': (
            'SELECT CASE\n'
            "         WHEN rental_duration <= 4 THEN 'короткий'\n"
            "         WHEN rental_duration = 5 THEN 'стандартный'\n"
            "         ELSE 'долгий'\n"
            '       END AS duration_label,\n'
            '       COUNT(*) AS films\n'
            'FROM film\n'
            'GROUP BY duration_label\n'
            'ORDER BY films DESC;'
        ),
        'position': 1,
        'expected_columns': ['duration_label', 'films'],
        'tables': ['film'],
        'expected_rows': 3,
    },
    {
        'topic': 'sakila-conditions',
        'slug': 'sakila-return-status',
        'title': 'Вернул ли клиент диски',
        'prompt': (
            'Покажите аренды клиента с customer_id = 75 начиная с 2005-08-01. Если диск '
            "не возвращён (return_date IS NULL), выведите 'не возвращён'. Столбцы: "
            'rental_id, title, rented_on (дата аренды без времени), returned_on (дата '
            'возврата без времени или текст). Сортировка: rental_date, затем rental_id.'
        ),
        'hint': (
            "COALESCE(date(r.return_date), 'не возвращён') — date(NULL) тоже NULL, "
            'поэтому сработает замена.'
        ),
        'starter': '',
        'solution': (
            'SELECT r.rental_id, f.title,\n'
            '       date(r.rental_date) AS rented_on,\n'
            "       COALESCE(date(r.return_date), 'не возвращён') AS returned_on\n"
            'FROM rental AS r\n'
            'JOIN inventory AS i ON i.inventory_id = r.inventory_id\n'
            'JOIN film AS f ON f.film_id = i.film_id\n'
            "WHERE r.customer_id = 75 AND r.rental_date >= '2005-08-01'\n"
            'ORDER BY r.rental_date, r.rental_id;'
        ),
        'position': 2,
        'expected_columns': ['rental_id', 'title', 'rented_on', 'returned_on'],
        'tables': ['rental', 'inventory', 'film'],
        'expected_rows': 14,
    },
    {
        'topic': 'sakila-conditions',
        'slug': 'sakila-store-rating-pivot',
        'title': 'Копии по рейтингам и магазинам',
        'prompt': (
            'Постройте сводную таблицу: для каждого рейтинга фильма число копий дисков в '
            'магазине 1 и в магазине 2. Столбцы: rating, store1_copies, store2_copies. '
            'Сортировка: rating.'
        ),
        'hint': (
            'SUM(CASE WHEN i.store_id = 1 THEN 1 ELSE 0 END) считает копии только '
            'первого магазина.'
        ),
        'starter': '',
        'solution': (
            'SELECT f.rating,\n'
            '       SUM(CASE WHEN i.store_id = 1 THEN 1 ELSE 0 END) AS store1_copies,\n'
            '       SUM(CASE WHEN i.store_id = 2 THEN 1 ELSE 0 END) AS store2_copies\n'
            'FROM film AS f\n'
            'JOIN inventory AS i ON i.film_id = f.film_id\n'
            'GROUP BY f.rating\n'
            'ORDER BY f.rating;'
        ),
        'position': 3,
        'expected_columns': ['rating', 'store1_copies', 'store2_copies'],
        'tables': ['film', 'inventory'],
        'expected_rows': 5,
    },
    {
        'topic': 'sakila-conditions',
        'slug': 'sakila-music-and-horror',
        'title': 'Актёры музыкальных фильмов и ужасов',
        'prompt': (
            'Найдите актёров, которые снимались и в категории Music, и в категории '
            'Horror. Используйте INTERSECT. Столбцы: first_name, last_name. Сортировка: '
            'last_name, затем first_name.'
        ),
        'hint': (
            'Напишите два одинаковых запроса с разными c.name и соедините их INTERSECT — '
            'останутся только строки, которые есть в обоих.'
        ),
        'starter': '',
        'solution': (
            'SELECT a.first_name, a.last_name\n'
            'FROM actor AS a\n'
            'JOIN film_actor AS fa ON fa.actor_id = a.actor_id\n'
            'JOIN film_category AS fc ON fc.film_id = fa.film_id\n'
            'JOIN category AS c ON c.category_id = fc.category_id\n'
            "WHERE c.name = 'Music'\n"
            'INTERSECT\n'
            'SELECT a.first_name, a.last_name\n'
            'FROM actor AS a\n'
            'JOIN film_actor AS fa ON fa.actor_id = a.actor_id\n'
            'JOIN film_category AS fc ON fc.film_id = fa.film_id\n'
            'JOIN category AS c ON c.category_id = fc.category_id\n'
            "WHERE c.name = 'Horror'\n"
            'ORDER BY last_name, first_name;'
        ),
        'position': 4,
        'expected_columns': ['first_name', 'last_name'],
        'tables': ['actor', 'film_actor', 'film_category', 'category'],
        'expected_rows': 115,
    },
    {
        'topic': 'sakila-windows',
        'slug': 'sakila-category-dense-rank',
        'title': 'Места категорий по числу фильмов',
        'prompt': (
            'Посчитайте фильмы в каждой категории и присвойте место через DENSE_RANK: у '
            'категорий с одинаковым числом фильмов место общее, следующее место не '
            'пропускается. Столбцы: name, films, place. Сортировка: place, затем name.'
        ),
        'hint': (
            'DENSE_RANK() OVER (ORDER BY films DESC). В отличие от RANK, после двух '
            'вторых мест идёт третье, а не четвёртое.'
        ),
        'starter': '',
        'solution': (
            'WITH c AS (\n'
            '    SELECT c.name, COUNT(*) AS films\n'
            '    FROM category AS c\n'
            '    JOIN film_category AS fc ON fc.category_id = c.category_id\n'
            '    GROUP BY c.category_id, c.name\n'
            ')\n'
            'SELECT name, films, DENSE_RANK() OVER (ORDER BY films DESC) AS place\n'
            'FROM c\n'
            'ORDER BY place, name;'
        ),
        'position': 1,
        'expected_columns': ['name', 'films', 'place'],
        'tables': ['category', 'film_category'],
        'expected_rows': 16,
    },
    {
        'topic': 'sakila-windows',
        'slug': 'sakila-monthly-lag',
        'title': 'Выручка месяц к месяцу',
        'prompt': (
            "Посчитайте выручку по месяцам (strftime('%Y-%m', payment_date)), выручку "
            'предыдущего месяца и разницу. Столбцы: month, revenue, prev_revenue, change '
            '— все суммы округлить до 2 знаков. Сортировка: month.'
        ),
        'hint': (
            'LAG(revenue) OVER (ORDER BY month) — значение из предыдущей строки. У '
            'первого месяца предыдущего нет, будет NULL.'
        ),
        'starter': '',
        'solution': (
            'WITH m AS (\n'
            "    SELECT strftime('%Y-%m', payment_date) AS month, SUM(amount) AS revenue\n"
            '    FROM payment\n'
            '    GROUP BY month\n'
            ')\n'
            'SELECT month, ROUND(revenue, 2) AS revenue,\n'
            '       ROUND(LAG(revenue) OVER (ORDER BY month), 2) AS prev_revenue,\n'
            '       ROUND(revenue - LAG(revenue) OVER (ORDER BY month), 2) AS change\n'
            'FROM m\n'
            'ORDER BY month;'
        ),
        'position': 2,
        'expected_columns': ['month', 'revenue', 'prev_revenue', 'change'],
        'tables': ['payment'],
        'expected_rows': 5,
    },
    {
        'topic': 'sakila-windows',
        'slug': 'sakila-first-rental',
        'title': 'Первая аренда клиента',
        'prompt': (
            'Для клиентов с customer_id от 1 до 10 найдите их самую первую аренду. '
            'Столбцы: customer_id, rental_date, title. Сортировка: customer_id.'
        ),
        'hint': (
            'ROW_NUMBER() OVER (PARTITION BY r.customer_id ORDER BY r.rental_date, '
            'r.rental_id) нумерует аренды каждого клиента заново; оставьте строки с '
            'номером 1.'
        ),
        'starter': '',
        'solution': (
            'WITH r AS (\n'
            '    SELECT r.customer_id, r.rental_date, f.title,\n'
            '           ROW_NUMBER() OVER (PARTITION BY r.customer_id\n'
            '                              ORDER BY r.rental_date, r.rental_id) AS rn\n'
            '    FROM rental AS r\n'
            '    JOIN inventory AS i ON i.inventory_id = r.inventory_id\n'
            '    JOIN film AS f ON f.film_id = i.film_id\n'
            '    WHERE r.customer_id BETWEEN 1 AND 10\n'
            ')\n'
            'SELECT customer_id, rental_date, title\n'
            'FROM r\n'
            'WHERE rn = 1\n'
            'ORDER BY customer_id;'
        ),
        'position': 3,
        'expected_columns': ['customer_id', 'rental_date', 'title'],
        'tables': ['rental', 'inventory', 'film'],
        'expected_rows': 10,
    },
    {
        'topic': 'sakila-recursion',
        'slug': 'sakila-may-calendar',
        'title': 'Календарь открытия проката',
        'prompt': (
            'Сгенерируйте даты с 2005-05-20 по 2005-05-31 и посчитайте аренды за каждый '
            'день, включая дни без аренд. Столбцы: day, rentals. Сортировка: day.'
        ),
        'hint': (
            "Рекурсивный CTE: стартовая дата и date(day, '+1 day') пока day < "
            "'2005-05-31'. Потом LEFT JOIN rental ON date(rental_date) = day."
        ),
        'starter': '',
        'solution': (
            'WITH RECURSIVE days(day) AS (\n'
            "    SELECT '2005-05-20'\n"
            '    UNION ALL\n'
            "    SELECT date(day, '+1 day') FROM days WHERE day < '2005-05-31'\n"
            ')\n'
            'SELECT d.day, COUNT(r.rental_id) AS rentals\n'
            'FROM days AS d\n'
            'LEFT JOIN rental AS r ON date(r.rental_date) = d.day\n'
            'GROUP BY d.day\n'
            'ORDER BY d.day;'
        ),
        'position': 1,
        'expected_columns': ['day', 'rentals'],
        'tables': ['rental'],
        'expected_rows': 12,
    },
    {
        'topic': 'sakila-recursion',
        'slug': 'sakila-price-grid',
        'title': 'Сетка цен с пропусками',
        'prompt': (
            'Сгенерируйте ряд цен 0.99, 1.99, 2.99, 3.99, 4.99 и для каждой посчитайте '
            'фильмы с такой ценой проката, включая цены, по которым фильмов нет. '
            'Столбцы: rental_rate, films. Сортировка: rental_rate.'
        ),
        'hint': (
            'WITH RECURSIVE rates(rate) AS (SELECT 0.99 UNION ALL SELECT ROUND(rate + 1, '
            '2) FROM rates WHERE rate < 4.99) — округление нужно, чтобы дробные числа '
            'совпали с ценами в таблице.'
        ),
        'starter': '',
        'solution': (
            'WITH RECURSIVE rates(rate) AS (\n'
            '    SELECT 0.99\n'
            '    UNION ALL\n'
            '    SELECT ROUND(rate + 1, 2) FROM rates WHERE rate < 4.99\n'
            ')\n'
            'SELECT r.rate AS rental_rate, COUNT(f.film_id) AS films\n'
            'FROM rates AS r\n'
            'LEFT JOIN film AS f ON f.rental_rate = r.rate\n'
            'GROUP BY r.rate\n'
            'ORDER BY r.rate;'
        ),
        'position': 2,
        'expected_columns': ['rental_rate', 'films'],
        'tables': ['film'],
        'expected_rows': 5,
    },
    {
        'topic': 'sakila-design',
        'slug': 'sakila-wishlist-table',
        'kind': 'modify',
        'title': 'Таблица «Хочу посмотреть»',
        'prompt': (
            'Создайте таблицу wishlist. Столбцы по порядку: customer_id INTEGER NOT NULL '
            '— ссылка на customer(customer_id); film_id INTEGER NOT NULL — ссылка на '
            'film(film_id); added_at TEXT NOT NULL со значением по умолчанию '
            'CURRENT_TIMESTAMP. Первичный ключ — (customer_id, film_id): один фильм '
            'нельзя добавить дважды. CHECK здесь не нужен. Проверка покажет описание '
            'столбцов.'
        ),
        'hint': (
            'PRIMARY KEY (customer_id, film_id) в конце описания таблицы, внешние ключи '
            '— REFERENCES прямо у столбцов.'
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы Sakila\n'
        ),
        'solution': (
            'CREATE TABLE wishlist (\n'
            '    customer_id INTEGER NOT NULL REFERENCES customer(customer_id),\n'
            '    film_id     INTEGER NOT NULL REFERENCES film(film_id),\n'
            '    added_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,\n'
            '    PRIMARY KEY (customer_id, film_id)\n'
            ');'
        ),
        'check': (
            'SELECT p.name AS column_name, upper(p.type) AS column_type, p."notnull" AS '
            'not_null, p.pk AS pk_position, upper(p.dflt_value) AS default_value, '
            '(SELECT f."table" FROM pragma_foreign_key_list(\'wishlist\') AS f WHERE '
            'f."from" = p.name) AS references_table, (SELECT sql LIKE \'%CHECK%\' FROM '
            "sqlite_master WHERE name = 'wishlist') AS has_check FROM "
            "pragma_table_info('wishlist') AS p ORDER BY p.cid"
        ),
        'position': 1,
        'expected_columns': ['column_name', 'column_type', 'not_null', 'pk_position', 'default_value', 'references_table', 'has_check'],
        'tables': ['customer', 'film'],
        'expected_rows': 3,
    },
    {
        'topic': 'sakila-design',
        'slug': 'sakila-store-revenue-view',
        'kind': 'modify',
        'title': 'Представление выручки магазинов',
        'prompt': (
            'Создайте представление store_revenue: для каждого магазина число платежей и '
            'выручка, принятые его сотрудниками (payment → staff → store). Столбцы: '
            'store_id, payments, revenue (2 знака). Проверка покажет тип объекта и '
            'содержимое представления.'
        ),
        'hint': (
            'Платёж принимает сотрудник (payment.staff_id), а сотрудник работает в '
            'магазине (staff.store_id).'
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы Sakila\n'
        ),
        'solution': (
            'CREATE VIEW store_revenue AS\n'
            'SELECT s.store_id, COUNT(p.payment_id) AS payments, ROUND(SUM(p.amount), 2) '
            'AS revenue\n'
            'FROM staff AS s\n'
            'JOIN payment AS p ON p.staff_id = s.staff_id\n'
            'GROUP BY s.store_id;'
        ),
        'check': (
            "SELECT (SELECT type FROM sqlite_master WHERE name = 'store_revenue') AS "
            'object_type, store_id, payments, revenue FROM store_revenue ORDER BY '
            'store_id'
        ),
        'position': 2,
        'expected_columns': ['object_type', 'store_id', 'payments', 'revenue'],
        'tables': ['store', 'staff', 'payment'],
        'expected_rows': 2,
    },
    {
        'topic': 'sakila-design',
        'slug': 'sakila-payment-date-index',
        'kind': 'modify',
        'title': 'Индекс по дате платежа',
        'prompt': (
            'Создайте индекс idx_payment_date по столбцу payment_date таблицы payment — '
            'он ускорит отчёты за период. Проверка покажет все индексы таблицы payment, '
            'созданные через CREATE INDEX.'
        ),
        'hint': 'Синтаксис: CREATE INDEX имя_индекса ON таблица (столбец); Имя индекса обычно начинают с idx_.',
        'starter': (
            '-- Изменения выполняются на временной копии базы Sakila\n'
        ),
        'solution': 'CREATE INDEX idx_payment_date ON payment (payment_date);',
        'check': (
            'SELECT il.name AS index_name, ii.name AS column_name, il."unique" AS '
            "is_unique FROM pragma_index_list('payment') AS il, "
            "pragma_index_info(il.name) AS ii WHERE il.origin = 'c' ORDER BY il.name, "
            'ii.seqno'
        ),
        'position': 3,
        'expected_columns': ['index_name', 'column_name', 'is_unique'],
        'tables': ['payment'],
        'expected_rows': 3,
    },
]
