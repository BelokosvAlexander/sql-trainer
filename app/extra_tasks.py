NEW_TOPICS = [
    (
        "text-dates",
        "Текст, даты и NULL",
        "Строковые функции, преобразование дат, вычисления с JULIANDAY и обработка отсутствующих значений.",
        4,
    ),
    (
        "sales",
        "Аналитика продаж",
        "Агрегаты по строкам счетов, CTE, HAVING и подзапросы, LEFT JOIN и анализ выручки.",
        5,
    ),
]


NEW_TASKS = [
    {
        "topic": "basics",
        "slug": "invoices-selected-countries",
        "title": "Счета трёх стран в диапазоне сумм",
        "prompt": (
            "Выведите счета, выставленные в USA, Canada или Brazil, сумма которых "
            "находится в диапазоне от 5 до 10 включительно. Требуемые столбцы: "
            "InvoiceId, BillingCity, BillingCountry, Total. Сортировка: Total по "
            "убыванию, затем BillingCity и InvoiceId по возрастанию."
        ),
        "hint": (
            "Для списка стран используйте IN, а для включительного диапазона сумм — "
            "BETWEEN. Оба значения границ BETWEEN входят в результат."
        ),
        "starter": (
            "SELECT InvoiceId, BillingCity, BillingCountry, Total\n"
            "FROM invoices\nORDER BY InvoiceId ASC;"
        ),
        "solution": (
            "SELECT InvoiceId, BillingCity, BillingCountry, Total\n"
            "FROM invoices\n"
            "WHERE BillingCountry IN ('USA', 'Canada', 'Brazil')\n"
            "  AND Total BETWEEN 5 AND 10\n"
            "ORDER BY Total DESC, BillingCity ASC, InvoiceId ASC;"
        ),
        "position": 5,
        "expected_columns": ["InvoiceId", "BillingCity", "BillingCountry", "Total"],
        "tables": ["invoices"],
        "expected_rows": 51,
    },
    {
        "topic": "joins",
        "slug": "albums-with-premium-tracks",
        "title": "Альбомы с треками дороже 0.99",
        "prompt": (
            "Выведите по одному разу каждый альбом, в котором есть хотя бы один трек "
            "с UnitPrice > 0.99, и название его исполнителя. Требуемые столбцы: "
            "AlbumId, AlbumTitle, ArtistName. Сортировка: ArtistName, AlbumTitle и "
            "AlbumId по возрастанию."
        ),
        "hint": (
            "Начните с tracks и соедините их с albums и artists. Если в альбоме "
            "несколько подходящих треков, устраните повторы через DISTINCT."
        ),
        "starter": (
            "SELECT al.AlbumId, al.Title AS AlbumTitle, ar.Name AS ArtistName\n"
            "FROM albums AS al\nJOIN artists AS ar ON ar.ArtistId = al.ArtistId;"
        ),
        "solution": (
            "SELECT DISTINCT al.AlbumId, al.Title AS AlbumTitle,\n"
            "       ar.Name AS ArtistName\n"
            "FROM tracks AS t\n"
            "JOIN albums AS al ON al.AlbumId = t.AlbumId\n"
            "JOIN artists AS ar ON ar.ArtistId = al.ArtistId\n"
            "WHERE t.UnitPrice > 0.99\n"
            "ORDER BY ArtistName ASC, AlbumTitle ASC, al.AlbumId ASC;"
        ),
        "position": 5,
        "expected_columns": ["AlbumId", "AlbumTitle", "ArtistName"],
        "tables": ["tracks", "albums", "artists"],
        "expected_rows": 12,
    },
    {
        "topic": "advanced",
        "slug": "tracks-above-genre-average",
        "title": "Треки длиннее среднего в своём жанре",
        "prompt": (
            "Сравните длительность каждого трека со средней длительностью треков "
            "того же жанра. Выведите 25 треков с наибольшим положительным превышением "
            "среднего. Столбцы: TrackId, TrackName, GenreName, Milliseconds, "
            "GenreAvgMilliseconds, ExcessMilliseconds. Среднее и превышение округлите "
            "до двух знаков. Сортировка: фактическое, ещё не округлённое превышение "
            "по убыванию, затем TrackId по возрастанию."
        ),
        "hint": (
            "В коррелированном подзапросе свяжите GenreId внутренней таблицы с "
            "GenreId внешнего трека. Без этой связи вычислится среднее по всем трекам."
        ),
        "starter": (
            "WITH TrackStats AS (\n"
            "    SELECT t.TrackId, t.Name AS TrackName,\n"
            "           g.Name AS GenreName, t.Milliseconds\n"
            "    FROM tracks AS t\n"
            "    JOIN genres AS g ON g.GenreId = t.GenreId\n"
            ")\nSELECT * FROM TrackStats\nLIMIT 25;"
        ),
        "solution": (
            "WITH TrackStats AS (\n"
            "    SELECT t.TrackId, t.Name AS TrackName,\n"
            "           g.Name AS GenreName, t.Milliseconds,\n"
            "           (SELECT AVG(t2.Milliseconds)\n"
            "            FROM tracks AS t2\n"
            "            WHERE t2.GenreId = t.GenreId) AS GenreAvg\n"
            "    FROM tracks AS t\n"
            "    JOIN genres AS g ON g.GenreId = t.GenreId\n"
            ")\n"
            "SELECT TrackId, TrackName, GenreName, Milliseconds,\n"
            "       ROUND(GenreAvg, 2) AS GenreAvgMilliseconds,\n"
            "       ROUND(Milliseconds - GenreAvg, 2) AS ExcessMilliseconds\n"
            "FROM TrackStats\n"
            "WHERE Milliseconds > GenreAvg\n"
            "ORDER BY Milliseconds - GenreAvg DESC, TrackId ASC\nLIMIT 25;"
        ),
        "position": 5,
        "expected_columns": [
            "TrackId", "TrackName", "GenreName", "Milliseconds",
            "GenreAvgMilliseconds", "ExcessMilliseconds",
        ],
        "tables": ["tracks", "genres"],
        "expected_rows": 25,
    },
    {
        "topic": "text-dates",
        "slug": "customer-contact-cards",
        "title": "Нормализованные карточки клиентов",
        "prompt": (
            "Для всех клиентов сформируйте полное имя из имени и фамилии через один "
            "пробел, а email приведите к нижнему регистру. Столбцы: CustomerId, "
            "FullName, NormalizedEmail. Сортировка: LastName, FirstName и CustomerId "
            "по возрастанию."
        ),
        "hint": (
            "В SQLite строки объединяются оператором ||. Для нижнего регистра "
            "используйте LOWER, а исходные поля оставьте доступными для ORDER BY."
        ),
        "starter": "SELECT CustomerId, FirstName, LastName, Email\nFROM customers;",
        "solution": (
            "SELECT CustomerId,\n"
            "       FirstName || ' ' || LastName AS FullName,\n"
            "       LOWER(Email) AS NormalizedEmail\n"
            "FROM customers\n"
            "ORDER BY LastName ASC, FirstName ASC, CustomerId ASC;"
        ),
        "position": 1,
        "expected_columns": ["CustomerId", "FullName", "NormalizedEmail"],
        "tables": ["customers"],
        "expected_rows": 59,
    },
    {
        "topic": "text-dates",
        "slug": "email-parts",
        "title": "Логин и домен email",
        "prompt": (
            "Для каждого клиента выделите из Email часть до первого символа @ и часть "
            "после него. Столбцы: CustomerId, Email, EmailLocalPart, EmailDomain. "
            "Сортировка: EmailDomain, EmailLocalPart и CustomerId по возрастанию."
        ),
        "hint": (
            "INSTR возвращает позицию первого @. В SUBSTR позиции начинаются с 1: "
            "длина логина на единицу меньше позиции @, домен начинается позже."
        ),
        "starter": "SELECT CustomerId, Email\nFROM customers\nORDER BY CustomerId ASC;",
        "solution": (
            "SELECT CustomerId, Email,\n"
            "       SUBSTR(Email, 1, INSTR(Email, '@') - 1) AS EmailLocalPart,\n"
            "       SUBSTR(Email, INSTR(Email, '@') + 1) AS EmailDomain\n"
            "FROM customers\n"
            "ORDER BY EmailDomain ASC, EmailLocalPart ASC, CustomerId ASC;"
        ),
        "position": 2,
        "expected_columns": ["CustomerId", "Email", "EmailLocalPart", "EmailDomain"],
        "tables": ["customers"],
        "expected_rows": 59,
    },
    {
        "topic": "text-dates",
        "slug": "composer-display-names",
        "title": "Подпись вместо неизвестного композитора",
        "prompt": (
            "Выведите 30 самых длинных треков. В ComposerDisplay покажите композитора, "
            "а если Composer равен NULL или после удаления пробелов по краям остаётся "
            "пустая строка, выведите «Не указан». Столбцы: TrackId, TrackName, "
            "ComposerDisplay, Milliseconds. Сортировка: Milliseconds по убыванию, "
            "затем TrackId по возрастанию."
        ),
        "hint": (
            "TRIM убирает краевые пробелы. NULLIF превращает пустую строку в NULL, "
            "после чего COALESCE выберет текстовую замену."
        ),
        "starter": (
            "SELECT TrackId, Name AS TrackName, Composer, Milliseconds\n"
            "FROM tracks\nORDER BY Milliseconds DESC, TrackId ASC\nLIMIT 30;"
        ),
        "solution": (
            "SELECT TrackId, Name AS TrackName,\n"
            "       COALESCE(NULLIF(TRIM(Composer), ''), 'Не указан') AS ComposerDisplay,\n"
            "       Milliseconds\nFROM tracks\n"
            "ORDER BY Milliseconds DESC, TrackId ASC\nLIMIT 30;"
        ),
        "position": 3,
        "expected_columns": ["TrackId", "TrackName", "ComposerDisplay", "Milliseconds"],
        "tables": ["tracks"],
        "expected_rows": 30,
    },
    {
        "topic": "text-dates",
        "slug": "march-2011-invoice-calendar",
        "title": "Календарь счетов марта 2011 года",
        "prompt": (
            "Выведите счета, относящиеся к марту 2011 года. InvoiceDay должен иметь "
            "формат YYYY-MM-DD, InvoiceTime — HH:MM:SS. Weekday должен содержать "
            "результат STRFTIME('%w', InvoiceDate): '0' для воскресенья и '6' для "
            "субботы. Столбцы: InvoiceId, InvoiceDay, InvoiceTime, Weekday. "
            "Сортировка: исходный InvoiceDate и InvoiceId по возрастанию."
        ),
        "hint": (
            "Задайте месяц полуинтервалом от начала марта до начала апреля. DATE и "
            "TIME извлекают компоненты даты, а %w возвращает номер дня недели текстом."
        ),
        "starter": (
            "SELECT InvoiceId, InvoiceDate\nFROM invoices\n"
            "ORDER BY InvoiceDate ASC, InvoiceId ASC;"
        ),
        "solution": (
            "SELECT InvoiceId,\n"
            "       DATE(InvoiceDate) AS InvoiceDay,\n"
            "       TIME(InvoiceDate) AS InvoiceTime,\n"
            "       STRFTIME('%w', InvoiceDate) AS Weekday\n"
            "FROM invoices\n"
            "WHERE InvoiceDate >= '2011-03-01'\n"
            "  AND InvoiceDate < '2011-04-01'\n"
            "ORDER BY InvoiceDate ASC, InvoiceId ASC;"
        ),
        "position": 4,
        "expected_columns": ["InvoiceId", "InvoiceDay", "InvoiceTime", "Weekday"],
        "tables": ["invoices"],
        "expected_rows": 7,
    },
    {
        "topic": "text-dates",
        "slug": "employee-tenure-2013",
        "title": "Стаж сотрудников на начало 2013 года",
        "prompt": (
            "Для каждого сотрудника рассчитайте стаж на фиксированную дату 2013-01-01 "
            "как разность с HireDate в днях, делённую на 365.25. Отбросьте дробную "
            "часть. Столбцы: EmployeeId, EmployeeName, HireDay, FullYears, где "
            "EmployeeName — полное имя через пробел, HireDay — дата найма YYYY-MM-DD. "
            "Сортировка: FullYears по убыванию, затем EmployeeId по возрастанию."
        ),
        "hint": (
            "JULIANDAY переводит даты в числа, поэтому их разность даёт количество "
            "дней. CAST к INTEGER отбрасывает дробную часть положительного результата."
        ),
        "starter": "SELECT EmployeeId, FirstName, LastName, HireDate\nFROM employees;",
        "solution": (
            "SELECT EmployeeId,\n"
            "       FirstName || ' ' || LastName AS EmployeeName,\n"
            "       DATE(HireDate) AS HireDay,\n"
            "       CAST((JULIANDAY('2013-01-01') - JULIANDAY(HireDate)) / 365.25 AS INTEGER) AS FullYears\n"
            "FROM employees\nORDER BY FullYears DESC, EmployeeId ASC;"
        ),
        "position": 5,
        "expected_columns": ["EmployeeId", "EmployeeName", "HireDay", "FullYears"],
        "tables": ["employees"],
        "expected_rows": 8,
    },
]

NEW_TASKS += [
    {
        "topic": "sales",
        "slug": "genre-sales-revenue",
        "title": "Выручка и проданные единицы по жанрам",
        "prompt": (
            "Для жанров, у которых есть продажи, рассчитайте общее количество "
            "проданных единиц и выручку по строкам счетов. Выручка строки равна "
            "UnitPrice * Quantity из invoice_items. Столбцы: GenreId, GenreName, "
            "UnitsSold, Revenue. Revenue округлите до двух знаков. Сортировка: "
            "Revenue по убыванию, затем GenreId по возрастанию."
        ),
        "hint": (
            "Группируйте по идентификатору и названию жанра. Суммируйте Quantity "
            "отдельно, а произведение цены на количество — внутри второго SUM."
        ),
        "starter": (
            "SELECT g.GenreId, g.Name AS GenreName, ii.Quantity, ii.UnitPrice\n"
            "FROM invoice_items AS ii\n"
            "JOIN tracks AS t ON t.TrackId = ii.TrackId\n"
            "JOIN genres AS g ON g.GenreId = t.GenreId;"
        ),
        "solution": (
            "SELECT g.GenreId, g.Name AS GenreName,\n"
            "       SUM(ii.Quantity) AS UnitsSold,\n"
            "       ROUND(SUM(ii.UnitPrice * ii.Quantity), 2) AS Revenue\n"
            "FROM invoice_items AS ii\n"
            "JOIN tracks AS t ON t.TrackId = ii.TrackId\n"
            "JOIN genres AS g ON g.GenreId = t.GenreId\n"
            "GROUP BY g.GenreId, g.Name\n"
            "ORDER BY Revenue DESC, g.GenreId ASC;"
        ),
        "position": 1,
        "expected_columns": ["GenreId", "GenreName", "UnitsSold", "Revenue"],
        "tables": ["invoice_items", "tracks", "genres"],
        "expected_rows": 24,
    },
    {
        "topic": "sales",
        "slug": "track-purchase-frequency",
        "title": "Треки по числу разных счетов",
        "prompt": (
            "Для каждого проданного трека посчитайте, в скольких разных счетах он "
            "встречается, сколько всего единиц продано и какую выручку он принёс. "
            "Выведите 20 треков с наибольшим числом разных счетов. Столбцы: TrackId, "
            "TrackName, InvoiceCount, UnitsSold, Revenue. Revenue округлите до двух "
            "знаков. Сортировка: InvoiceCount по убыванию, UnitsSold по убыванию, "
            "затем TrackId по возрастанию."
        ),
        "hint": (
            "Число строк и число разных счетов — разные показатели. Для второго "
            "используйте COUNT(DISTINCT InvoiceId), а для единиц — SUM(Quantity)."
        ),
        "starter": (
            "SELECT t.TrackId, t.Name AS TrackName,\n"
            "       ii.InvoiceId, ii.Quantity, ii.UnitPrice\n"
            "FROM invoice_items AS ii\nJOIN tracks AS t ON t.TrackId = ii.TrackId;"
        ),
        "solution": (
            "SELECT t.TrackId, t.Name AS TrackName,\n"
            "       COUNT(DISTINCT ii.InvoiceId) AS InvoiceCount,\n"
            "       SUM(ii.Quantity) AS UnitsSold,\n"
            "       ROUND(SUM(ii.UnitPrice * ii.Quantity), 2) AS Revenue\n"
            "FROM invoice_items AS ii\nJOIN tracks AS t ON t.TrackId = ii.TrackId\n"
            "GROUP BY t.TrackId, t.Name\n"
            "ORDER BY InvoiceCount DESC, UnitsSold DESC, t.TrackId ASC\nLIMIT 20;"
        ),
        "position": 2,
        "expected_columns": ["TrackId", "TrackName", "InvoiceCount", "UnitsSold", "Revenue"],
        "tables": ["invoice_items", "tracks"],
        "expected_rows": 20,
    },
    {
        "topic": "sales",
        "slug": "genre-sales-2010-with-zeros",
        "title": "Продажи жанров в 2010 году с нулевыми значениями",
        "prompt": (
            "Для каждого жанра, включая жанры без продаж, рассчитайте количество "
            "проданных единиц и выручку за 2010 год. При отсутствии продаж оба "
            "показателя должны быть равны нулю. Столбцы: GenreId, GenreName, UnitsSold, "
            "Revenue. Revenue округлите до двух знаков. Сортировка: Revenue по "
            "убыванию, UnitsSold по убыванию, затем GenreId по возрастанию."
        ),
        "hint": (
            "Сначала отфильтруйте продажи 2010 года в CTE, затем присоедините его к "
            "полному списку жанров через LEFT JOIN. После SUM замените NULL нулём."
        ),
        "starter": (
            "SELECT g.GenreId, g.Name AS GenreName\nFROM genres AS g\n"
            "ORDER BY g.GenreId ASC;"
        ),
        "solution": (
            "WITH Sales2010 AS (\n"
            "    SELECT ii.TrackId, ii.Quantity, ii.UnitPrice\n"
            "    FROM invoice_items AS ii\n"
            "    JOIN invoices AS i ON i.InvoiceId = ii.InvoiceId\n"
            "    WHERE i.InvoiceDate >= '2010-01-01'\n"
            "      AND i.InvoiceDate < '2011-01-01'\n"
            ")\n"
            "SELECT g.GenreId, g.Name AS GenreName,\n"
            "       COALESCE(SUM(s.Quantity), 0) AS UnitsSold,\n"
            "       ROUND(COALESCE(SUM(s.UnitPrice * s.Quantity), 0), 2) AS Revenue\n"
            "FROM genres AS g\n"
            "LEFT JOIN tracks AS t ON t.GenreId = g.GenreId\n"
            "LEFT JOIN Sales2010 AS s ON s.TrackId = t.TrackId\n"
            "GROUP BY g.GenreId, g.Name\n"
            "ORDER BY Revenue DESC, UnitsSold DESC, g.GenreId ASC;"
        ),
        "position": 3,
        "expected_columns": ["GenreId", "GenreName", "UnitsSold", "Revenue"],
        "tables": ["genres", "tracks", "invoice_items", "invoices"],
        "expected_rows": 25,
    },
    {
        "topic": "sales",
        "slug": "above-average-years",
        "title": "Годы с выручкой выше среднего",
        "prompt": (
            "Сначала рассчитайте выручку каждого календарного года. Затем выведите "
            "только годы, чья выручка строго выше средней годовой выручки среди всех "
            "лет, представленных в счетах. Столбцы: Year, InvoiceCount (число счетов), "
            "Revenue (выручка года) и AverageInvoice (средняя сумма одного счёта за "
            "год). Денежные значения округлите до двух знаков. Сортировка: Year по "
            "возрастанию."
        ),
        "hint": (
            "CTE с годовыми итогами можно использовать дважды: во внешнем SELECT и "
            "в скалярном подзапросе, который вычисляет AVG от годовых значений Revenue."
        ),
        "starter": (
            "WITH Annual AS (\n"
            "    SELECT STRFTIME('%Y', InvoiceDate) AS Year, Total\n"
            "    FROM invoices\n)\nSELECT * FROM Annual;"
        ),
        "solution": (
            "WITH Annual AS (\n"
            "    SELECT STRFTIME('%Y', InvoiceDate) AS Year,\n"
            "           COUNT(*) AS InvoiceCount,\n"
            "           SUM(Total) AS Revenue,\n"
            "           AVG(Total) AS AverageInvoice\n"
            "    FROM invoices\n"
            "    GROUP BY STRFTIME('%Y', InvoiceDate)\n"
            ")\n"
            "SELECT Year, InvoiceCount,\n"
            "       ROUND(Revenue, 2) AS Revenue,\n"
            "       ROUND(AverageInvoice, 2) AS AverageInvoice\n"
            "FROM Annual\n"
            "WHERE Revenue > (SELECT AVG(Revenue) FROM Annual)\n"
            "ORDER BY Year ASC;"
        ),
        "position": 4,
        "expected_columns": ["Year", "InvoiceCount", "Revenue", "AverageInvoice"],
        "tables": ["invoices"],
        "expected_rows": 3,
    },
    {
        "topic": "sales",
        "slug": "support-agent-revenue",
        "title": "Клиенты и выручка менеджеров поддержки",
        "prompt": (
            "Для каждого сотрудника с Title = 'Sales Support Agent' рассчитайте число "
            "закреплённых клиентов, число их счетов и суммарную выручку. Включите "
            "менеджера без клиентов или счетов; в этом случае Revenue равен нулю. "
            "Столбцы: EmployeeId, EmployeeName, CustomerCount, InvoiceCount, Revenue. "
            "EmployeeName — полное имя через пробел, Revenue округлите до двух знаков. "
            "Сортировка: Revenue по убыванию, затем EmployeeId по возрастанию."
        ),
        "hint": (
            "После присоединения счетов клиент повторяется. Для клиентов используйте "
            "COUNT(DISTINCT CustomerId), а для счетов COUNT(InvoiceId), чтобы NULL "
            "из LEFT JOIN не увеличивал счётчик."
        ),
        "starter": (
            "SELECT e.EmployeeId, e.FirstName, e.LastName,\n"
            "       c.CustomerId, i.InvoiceId, i.Total\n"
            "FROM employees AS e\n"
            "LEFT JOIN customers AS c ON c.SupportRepId = e.EmployeeId\n"
            "LEFT JOIN invoices AS i ON i.CustomerId = c.CustomerId\n"
            "WHERE e.Title = 'Sales Support Agent';"
        ),
        "solution": (
            "SELECT e.EmployeeId,\n"
            "       e.FirstName || ' ' || e.LastName AS EmployeeName,\n"
            "       COUNT(DISTINCT c.CustomerId) AS CustomerCount,\n"
            "       COUNT(i.InvoiceId) AS InvoiceCount,\n"
            "       ROUND(COALESCE(SUM(i.Total), 0), 2) AS Revenue\n"
            "FROM employees AS e\n"
            "LEFT JOIN customers AS c ON c.SupportRepId = e.EmployeeId\n"
            "LEFT JOIN invoices AS i ON i.CustomerId = c.CustomerId\n"
            "WHERE e.Title = 'Sales Support Agent'\n"
            "GROUP BY e.EmployeeId, e.FirstName, e.LastName\n"
            "ORDER BY Revenue DESC, e.EmployeeId ASC;"
        ),
        "position": 5,
        "expected_columns": [
            "EmployeeId", "EmployeeName", "CustomerCount", "InvoiceCount", "Revenue",
        ],
        "tables": ["employees", "customers", "invoices"],
        "expected_rows": 3,
    },
]
