"""Статьи раздела «Теория» — по одной на каждую тему курса.

Разметка тела статьи (её разбирает app/theory.py):
    ## Заголовок раздела
    обычный абзац; `код` внутри строки и **жирный** текст
    - пункт списка
    > Совет или предупреждение
    ```sql chinook        — пример, который выполняется на базе Chinook
    ```sql sakila         — пример на базе Sakila
    ```sql                — фрагмент без запуска (например, INSERT)

Примеры с указанной базой проверяются тестом: каждый должен выполняться
без ошибок, поэтому их можно открыть в свободной консоли.
"""

ARTICLES = [
    {
        "slug": "select-basics",
        "title": "SELECT: выбор, фильтрация и сортировка",
        "summary": "Из каких частей состоит запрос, в каком порядке они выполняются и как отбирать и упорядочивать строки.",
        "topics": ["basics"],
        "body": """
## Из чего состоит запрос
Любой запрос на чтение строится из одних и тех же частей. Пишутся они в одном порядке, а выполняются — в другом:
- `FROM` — из какой таблицы берём строки;
- `WHERE` — какие строки оставляем;
- `SELECT` — какие столбцы и вычисления показываем;
- `ORDER BY` — как сортируем результат;
- `LIMIT` — сколько строк выводим.
> Поскольку `WHERE` выполняется раньше `SELECT`, псевдоним столбца из `SELECT` нельзя использовать в `WHERE`. А вот в `ORDER BY` — можно.

## Столбцы и псевдонимы
После `SELECT` перечисляют нужные столбцы через запятую. `AS` задаёт столбцу новое имя — так результат совпадёт с тем, что требует задание. В списке можно сразу считать выражения.
```sql chinook
SELECT TrackId,
       Name AS TrackName,
       ROUND(Milliseconds / 60000.0, 1) AS Minutes
FROM tracks
LIMIT 5;
```
`SELECT *` удобен, чтобы посмотреть на таблицу, но в решениях лучше перечислять столбцы явно: проверка сравнивает и их состав, и порядок.

## Условия в WHERE
Условия объединяются через `AND` (все сразу) и `OR` (хотя бы одно). У `AND` приоритет выше, поэтому смешанные условия заключайте в скобки.
- `IN ('A', 'B')` — значение из списка;
- `BETWEEN 5 AND 10` — диапазон, обе границы включаются;
- `LIKE 'S%'` — шаблон: `%` означает любое число символов, `_` — ровно один;
- `IS NULL` / `IS NOT NULL` — проверка на отсутствие значения.
```sql sakila
SELECT film_id, title, rating, length
FROM film
WHERE rating IN ('G', 'PG')
  AND length BETWEEN 46 AND 50
ORDER BY length, title;
```
> Сравнение `= NULL` никогда не бывает истинным. Для пустых значений всегда пишите `IS NULL`.

## Сортировка и LIMIT
`ORDER BY` принимает несколько столбцов: сначала строки сортируются по первому, при равенстве — по второму и так далее. `DESC` — по убыванию, `ASC` (по умолчанию) — по возрастанию.
Если сортировать только по неуникальному столбцу, порядок одинаковых строк не определён и может меняться. Поэтому в конец списка обычно добавляют первичный ключ — так результат становится однозначным.
```sql chinook
SELECT CustomerId, FirstName, LastName, Country
FROM customers
ORDER BY Country, LastName, CustomerId
LIMIT 10;
```

## Уникальные значения
`DISTINCT` убирает повторяющиеся строки результата. Он применяется ко всем выбранным столбцам вместе, а не к одному.
```sql sakila
SELECT DISTINCT rating
FROM film
ORDER BY rating;
```
""",
    },
    {
        "slug": "joins-grouping",
        "title": "Соединения таблиц и группировка",
        "summary": "INNER и LEFT JOIN, таблицы-связки, самосоединение, агрегатные функции, GROUP BY и HAVING.",
        "topics": ["joins"],
        "body": """
## Зачем соединять таблицы
В нормализованной базе данные разнесены по таблицам: у трека хранится только `AlbumId`, а название альбома лежит в `albums`. `JOIN` собирает строки обратно по совпадению ключей, условие совпадения пишется после `ON`.
```sql chinook
SELECT t.Name AS TrackName, al.Title AS AlbumTitle, ar.Name AS ArtistName
FROM tracks AS t
JOIN albums AS al ON al.AlbumId = t.AlbumId
JOIN artists AS ar ON ar.ArtistId = al.ArtistId
LIMIT 5;
```
Короткие псевдонимы таблиц (`t`, `al`) делают запрос читаемым и снимают неоднозначность, когда столбцы в разных таблицах называются одинаково.

## INNER и LEFT JOIN
- `JOIN` (он же `INNER JOIN`) оставляет только строки, для которых нашлась пара.
- `LEFT JOIN` сохраняет все строки левой таблицы; если пары нет, столбцы правой будут `NULL`.
На этом построен приём «найти то, чего нет»: присоединяем через `LEFT JOIN` и оставляем строки, где у правой таблицы `NULL`.
```sql sakila
SELECT c.name AS category, COUNT(fc.film_id) AS films
FROM category AS c
LEFT JOIN film_category AS fc ON fc.category_id = c.category_id
GROUP BY c.category_id, c.name
ORDER BY films DESC, category;
```

## Связь «многие ко многим»
Фильм может относиться к нескольким актёрам, а актёр — сниматься во многих фильмах. Такая связь хранится в отдельной таблице-связке (`film_actor` в Sakila, `playlist_track` в Chinook), и для перехода нужны два соединения.
```sql sakila
SELECT a.first_name, a.last_name, f.title
FROM actor AS a
JOIN film_actor AS fa ON fa.actor_id = a.actor_id
JOIN film AS f ON f.film_id = fa.film_id
WHERE a.actor_id = 1
ORDER BY f.title
LIMIT 5;
```

## Самосоединение
Если строка ссылается на другую строку той же таблицы (сотрудник — на руководителя), таблицу соединяют саму с собой под двумя псевдонимами.
```sql chinook
SELECT e.FirstName || ' ' || e.LastName AS Employee,
       m.FirstName || ' ' || m.LastName AS Manager
FROM employees AS e
LEFT JOIN employees AS m ON m.EmployeeId = e.ReportsTo;
```

## Агрегаты и GROUP BY
Агрегатные функции сворачивают много строк в одно значение: `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`. С `GROUP BY` они считаются отдельно для каждой группы.
- `COUNT(*)` считает строки, `COUNT(столбец)` — только непустые значения, `COUNT(DISTINCT столбец)` — разные значения.
- Каждый столбец в `SELECT` должен быть либо в `GROUP BY`, либо внутри агрегата.
- `WHERE` фильтрует строки до группировки, `HAVING` — готовые группы после неё.
```sql chinook
SELECT BillingCountry, COUNT(*) AS Invoices, ROUND(SUM(Total), 2) AS Revenue
FROM invoices
GROUP BY BillingCountry
HAVING COUNT(*) >= 20
ORDER BY Revenue DESC;
```
""",
    },
    {
        "slug": "subqueries-windows",
        "title": "Подзапросы, CTE и оконные функции",
        "summary": "Скалярные и коррелированные подзапросы, WITH, нумерация строк внутри групп и нарастающие итоги.",
        "topics": ["advanced"],
        "body": """
## Подзапрос
Подзапрос — это запрос внутри другого запроса. Если он возвращает одно число, его можно использовать как обычное значение, например в условии.
```sql chinook
SELECT TrackId, Name, Milliseconds
FROM tracks
WHERE Milliseconds > (SELECT AVG(Milliseconds) * 3 FROM tracks)
ORDER BY Milliseconds DESC
LIMIT 5;
```
Подзапрос, возвращающий столбец значений, ставят после `IN`.

## Коррелированный подзапрос
Если внутренний запрос ссылается на столбец внешнего, он выполняется заново для каждой строки. Так сравнивают значение со средним «по своей группе».
```sql sakila
SELECT f.title, f.length, f.rating
FROM film AS f
WHERE f.length > (SELECT AVG(x.length) FROM film AS x WHERE x.rating = f.rating) + 60
ORDER BY f.length DESC;
```

## CTE: запрос по шагам
`WITH имя AS (...)` даёт промежуточному результату имя, и дальше к нему обращаются как к таблице. Сложную задачу удобно разбить на шаги: сначала посчитать итоги, потом отфильтровать или отсортировать. Одно CTE можно использовать несколько раз.
```sql sakila
WITH paid AS (
    SELECT customer_id, SUM(amount) AS total
    FROM payment
    GROUP BY customer_id
)
SELECT customer_id, ROUND(total, 2) AS total
FROM paid
WHERE total > (SELECT AVG(total) FROM paid) * 1.5
ORDER BY total DESC;
```

## Оконные функции
Оконная функция считает значение по набору строк («окну»), но, в отличие от `GROUP BY`, не схлопывает строки. Окно задаётся после `OVER`:
- `PARTITION BY` — на какие группы делить строки;
- `ORDER BY` — порядок внутри группы.
Функции нумерации: `ROW_NUMBER()` даёт уникальные номера, `RANK()` даёт одинаковый номер равным значениям и пропускает следующие, `DENSE_RANK()` — без пропусков.
```sql chinook
SELECT GenreId, Name, Milliseconds,
       ROW_NUMBER() OVER (PARTITION BY GenreId ORDER BY Milliseconds DESC) AS Place
FROM tracks
WHERE GenreId IN (1, 2)
ORDER BY GenreId, Place
LIMIT 6;
```
> Фильтровать по результату оконной функции в том же `WHERE` нельзя: окна считаются позже. Оберните запрос в CTE и отберите строки снаружи, например `WHERE Place <= 3`.

## Нарастающий итог
`SUM(...) OVER (ORDER BY ...)` складывает значения от первой строки до текущей.
```sql sakila
SELECT date(payment_date) AS day,
       ROUND(SUM(amount), 2) AS revenue,
       ROUND(SUM(SUM(amount)) OVER (ORDER BY date(payment_date)), 2) AS running_total
FROM payment
WHERE payment_date < '2005-05-31'
GROUP BY day
ORDER BY day;
```
""",
    },
    {
        "slug": "text-dates-null",
        "title": "Строки, даты и NULL",
        "summary": "Склейка и разбор строк, даты в SQLite, разница между датами и правила работы с отсутствующими значениями.",
        "topics": ["text-dates"],
        "body": """
## Строковые функции
- `a || b` — склейка строк (в других СУБД — `CONCAT`);
- `UPPER`, `LOWER` — регистр;
- `SUBSTR(s, начало, длина)` — подстрока, позиции считаются с 1;
- `INSTR(s, 'x')` — позиция первого вхождения или 0;
- `TRIM`, `REPLACE`, `LENGTH`.
```sql chinook
SELECT Email,
       SUBSTR(Email, INSTR(Email, '@') + 1) AS Domain,
       UPPER(LastName) || ', ' || FirstName AS Card
FROM customers
LIMIT 5;
```

## Даты в SQLite
Отдельного типа для дат в SQLite нет: даты хранятся текстом в формате `ГГГГ-ММ-ДД ЧЧ:ММ:СС`. Благодаря этому формату их можно сравнивать как строки, а для разбора есть функции:
- `date(x)` и `time(x)` — дата и время отдельно;
- `strftime('%Y-%m', x)` — любой формат: `%Y` год, `%m` месяц, `%d` день, `%w` день недели (0 — воскресенье);
- `julianday(x)` — дата как число дней; разность двух таких чисел — промежуток в днях.
```sql sakila
SELECT rental_id,
       date(rental_date) AS rented,
       ROUND(julianday(return_date) - julianday(rental_date), 1) AS days
FROM rental
WHERE customer_id = 5
ORDER BY rental_date
LIMIT 5;
```
> Период удобно задавать полуинтервалом: `x >= '2012-01-01' AND x < '2013-01-01'`. Так в него попадут и записи последнего дня с ненулевым временем.

## Что такое NULL
`NULL` означает «значение неизвестно». Любая арифметика и любое сравнение с `NULL` дают `NULL`, а `WHERE` пропускает только истинные условия. Поэтому:
- проверять нужно через `IS NULL` и `IS NOT NULL`;
- `COALESCE(a, b, ...)` возвращает первое непустое значение — так подставляют замену;
- `NULLIF(a, b)` возвращает `NULL`, если `a = b`; удобно превращать пустую строку в `NULL`;
- агрегаты (`SUM`, `AVG`, `COUNT(столбец)`) пропускают `NULL`.
```sql chinook
SELECT Name, COALESCE(Composer, 'Не указан') AS Composer
FROM tracks
WHERE AlbumId = 1
LIMIT 5;
```
```sql sakila
SELECT COUNT(*) AS rentals, COUNT(return_date) AS returned
FROM rental;
```
""",
    },
    {
        "slug": "analytics",
        "title": "Аналитические запросы: от вопроса к отчёту",
        "summary": "Как собирать отчёты по продажам и прокату: уровень детализации, двойной счёт, нулевые строки и доли от итога.",
        "topics": ["sales"],
        "body": """
## Начните с вопроса и уровня детализации
Прежде чем писать запрос, ответьте на два вопроса: что именно считаем (выручку, количество, число клиентов) и что будет одной строкой результата (жанр, месяц, сотрудник). Строка результата — это и есть то, что попадает в `GROUP BY`.

## Где лежат деньги
- В Chinook итог счёта хранится в `invoices.Total`, а продажи отдельных треков — в `invoice_items`: выручка строки равна `UnitPrice * Quantity`.
- В Sakila платежи лежат в `payment.amount`. Путь от платежа к фильму: `payment → rental → inventory → film`.
```sql chinook
SELECT g.Name AS Genre, ROUND(SUM(ii.UnitPrice * ii.Quantity), 2) AS Revenue
FROM invoice_items AS ii
JOIN tracks AS t ON t.TrackId = ii.TrackId
JOIN genres AS g ON g.GenreId = t.GenreId
GROUP BY g.GenreId, g.Name
ORDER BY Revenue DESC
LIMIT 5;
```

## Ловушка двойного счёта
Каждый `JOIN` к таблице «многие» размножает строки. Если присоединить к клиентам и счета, и что-то ещё, сумма счетов посчитается несколько раз. Защита:
- считайте различные значения через `COUNT(DISTINCT ...)`;
- или сначала агрегируйте каждую таблицу в своём CTE, а затем соединяйте готовые итоги.

## Группы без данных
Чтобы в отчёт попали жанры или сотрудники без продаж, начинайте с полного справочника и присоединяйте факты через `LEFT JOIN`. Пустые суммы превращайте в ноль через `COALESCE`.
```sql sakila
SELECT s.first_name AS staff, COUNT(p.payment_id) AS payments,
       ROUND(COALESCE(SUM(p.amount), 0), 2) AS revenue
FROM staff AS s
LEFT JOIN payment AS p ON p.staff_id = s.staff_id
GROUP BY s.staff_id
ORDER BY revenue DESC;
```

## Доля от итога
Оконная функция без `PARTITION BY` видит весь результат, поэтому `SUM(...) OVER ()` даёт общий итог в каждой строке. Разделив на него, получаем долю.
```sql sakila
SELECT c.name AS category,
       ROUND(SUM(p.amount), 2) AS revenue,
       ROUND(100.0 * SUM(p.amount) / SUM(SUM(p.amount)) OVER (), 1) AS percent
FROM payment AS p
JOIN rental AS r ON r.rental_id = p.rental_id
JOIN inventory AS i ON i.inventory_id = r.inventory_id
JOIN film_category AS fc ON fc.film_id = i.film_id
JOIN category AS c ON c.category_id = fc.category_id
GROUP BY c.category_id
ORDER BY revenue DESC
LIMIT 5;
```
> Умножайте на `100.0`, а не на `100`: деление двух целых в SQLite отбрасывает дробную часть.
""",
    },
    {
        "slug": "union-exists",
        "title": "UNION, EXISTS и подзапросы в FROM",
        "summary": "Объединение результатов, проверка существования строк, ловушка NOT IN и виртуальные таблицы.",
        "topics": ["set-subqueries"],
        "body": """
## UNION и UNION ALL
`UNION` ставит результаты двух запросов друг под другом. Требования: одинаковое число столбцов и совместимые типы; имена столбцов берутся из первого запроса.
- `UNION ALL` оставляет все строки как есть;
- `UNION` дополнительно убирает дубликаты (и работает медленнее).
`ORDER BY` пишется один раз, в самом конце, и сортирует уже объединённый результат.
```sql chinook
SELECT 'Сотрудник' AS Kind, FirstName || ' ' || LastName AS Person, City
FROM employees
UNION ALL
SELECT 'Клиент', FirstName || ' ' || LastName, City
FROM customers
WHERE City = 'Calgary'
ORDER BY Kind, Person;
```
Похожие операции: `INTERSECT` — строки, которые есть в обоих результатах, `EXCEPT` — строки первого результата, которых нет во втором.

## FULL OUTER JOIN через UNION
Если СУБД не поддерживает полное внешнее соединение (как MySQL), его собирают так: получают полный список ключей через `UNION`, а затем присоединяют к нему обе стороны через `LEFT JOIN`.

## EXISTS и NOT EXISTS
`EXISTS (подзапрос)` истинно, если подзапрос вернул хотя бы одну строку. Пример ниже находит клиентов, которые ничего не брали в 2006 году. Сами значения не важны, поэтому внутри принято писать `SELECT 1`. Обычно подзапрос коррелирован — связан с внешней строкой.
```sql sakila
SELECT c.customer_id, c.first_name, c.last_name
FROM customer AS c
WHERE NOT EXISTS (
    SELECT 1 FROM rental AS r
    WHERE r.customer_id = c.customer_id
      AND r.rental_date >= '2006-01-01'
)
ORDER BY c.customer_id
LIMIT 10;
```
> `NOT IN (подзапрос)` опасен: если подзапрос вернёт хотя бы один `NULL`, условие не будет истинным ни для одной строки. `NOT EXISTS` такой проблемы не имеет.

## Подзапрос в FROM
Результат подзапроса можно использовать как таблицу — у него обязательно должен быть псевдоним. Так делают «агрегат от агрегата»: сначала итоги по клиенту, потом среднее этих итогов.
```sql chinook
SELECT Country, ROUND(AVG(Spent), 2) AS AvgSpent, COUNT(*) AS Customers
FROM (
    SELECT c.Country, SUM(i.Total) AS Spent
    FROM customers AS c
    JOIN invoices AS i ON i.CustomerId = c.CustomerId
    GROUP BY c.CustomerId
) AS per_customer
GROUP BY Country
HAVING COUNT(*) >= 3
ORDER BY AvgSpent DESC;
```
""",
    },
    {
        "slug": "functions-pagination",
        "title": "Числа, CASE и постраничный вывод",
        "summary": "Округление и деление, приведение типов, условные выражения CASE и выборка страниц через LIMIT и OFFSET.",
        "topics": ["functions"],
        "body": """
## Числа и округление
- `ROUND(x, n)` — до `n` знаков после запятой;
- `CEIL(x)` и `FLOOR(x)` — до целого вверх и вниз;
- `ABS(x)` — модуль, `%` — остаток от деления;
- `CAST(x AS INTEGER)` и `CAST(x AS REAL)` — приведение типов.
> Деление двух целых чисел в SQLite — целочисленное: `5 / 2` даёт `2`. Чтобы получить `2.5`, сделайте одно из чисел дробным: `5 / 2.0` или `5 * 1.0 / 2`.
```sql chinook
SELECT InvoiceId, Total,
       CEIL(Total) AS Up, FLOOR(Total) AS Down,
       ROUND(Total * 0.9, 2) AS Minus10
FROM invoices
LIMIT 5;
```

## CASE — условие внутри запроса
`CASE WHEN условие THEN значение ... ELSE значение END` вычисляет значение по первому подходящему условию. Его используют в `SELECT`, в `GROUP BY` (группировка по категориям), в `ORDER BY` (свой порядок) и внутри агрегатов (подсчёт по условию).
```sql sakila
SELECT rating,
       COUNT(*) AS films,
       SUM(CASE WHEN rental_rate = 0.99 THEN 1 ELSE 0 END) AS cheap
FROM film
GROUP BY rating
ORDER BY CASE rating WHEN 'G' THEN 1 WHEN 'PG' THEN 2 WHEN 'PG-13' THEN 3
                     WHEN 'R' THEN 4 ELSE 5 END;
```
Если ни одно условие не подошло и `ELSE` нет, результат — `NULL`.

## Постраничный вывод
`LIMIT n` ограничивает число строк, `OFFSET m` пропускает первые `m`. Для страницы номер `p` при размере `n`: `LIMIT n OFFSET (p - 1) * n`.
```sql sakila
SELECT film_id, title
FROM film
ORDER BY title, film_id
LIMIT 5 OFFSET 10;
```
> Без однозначного `ORDER BY` страницы могут пересекаться или терять строки: всегда добавляйте уникальный столбец в конец сортировки.
""",
    },
    {
        "slug": "dml-ddl",
        "title": "Изменение данных и структуры таблиц",
        "summary": "INSERT, UPDATE, DELETE, CREATE и ALTER TABLE, ограничения целостности и транзакции.",
        "topics": ["modify"],
        "body": """
## Как устроена песочница
В заданиях темы «Изменение данных» ваш скрипт выполняется на свежей копии учебной базы в памяти. После него запускается проверочный запрос, и его результат сравнивается с результатом эталона. Настоящая база не меняется, поэтому экспериментировать можно смело.

## INSERT — добавить строки
Перечисляйте столбцы явно: так команда не сломается, если в таблицу добавят новый столбец. Столбец первичного ключа `INTEGER PRIMARY KEY` можно не указывать — SQLite выдаст следующий номер сам.
```sql
INSERT INTO genres (Name) VALUES ('Synthwave');

INSERT INTO playlists (Name)
VALUES ('Утро'), ('День'), ('Вечер');
```
`INSERT ... SELECT` вставляет результат запроса — удобно для копирования и архивов.

## UPDATE и DELETE
Обе команды без `WHERE` затрагивают все строки таблицы. Сначала напишите `SELECT` с тем же `WHERE` и убедитесь, что он находит нужные строки, и только потом меняйте его на `UPDATE` или `DELETE`.
```sql
UPDATE film
SET rental_rate = rental_rate + 1
WHERE film_id IN (SELECT film_id FROM film_category WHERE category_id = 4);

DELETE FROM playlist_track
WHERE PlaylistId = 10;
```

## CREATE TABLE и ограничения
Ограничения защищают данные от ошибок на уровне базы:
- `PRIMARY KEY` — уникальный идентификатор строки;
- `NOT NULL` — значение обязательно;
- `UNIQUE` — без повторов;
- `CHECK (условие)` — значение должно удовлетворять условию;
- `REFERENCES таблица(столбец)` — внешний ключ, ссылка на существующую строку;
- `DEFAULT` — значение по умолчанию.
```sql
CREATE TABLE IF NOT EXISTS film_reviews (
    review_id INTEGER PRIMARY KEY,
    film_id   INTEGER NOT NULL REFERENCES film(film_id),
    stars     INTEGER NOT NULL CHECK (stars BETWEEN 1 AND 5),
    comment   TEXT,
    created   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```
`ALTER TABLE ... ADD COLUMN` добавляет столбец в существующую таблицу; новые значения затем заполняют через `UPDATE`.

## Транзакции
Транзакция объединяет несколько команд в одно целое: либо выполняются все, либо ни одна.
```sql
BEGIN;
UPDATE inventory SET store_id = 2 WHERE inventory_id = 1;
UPDATE inventory SET store_id = 1 WHERE inventory_id = 2;
COMMIT;   -- или ROLLBACK, чтобы отменить обе команды
```
Сам тренажёр использует транзакции, например, при регистрации и при сохранении задания вместе с тегами. Их видно в SQL-журнале внизу страницы.
""",
    },
]
