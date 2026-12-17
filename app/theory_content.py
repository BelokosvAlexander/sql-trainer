"""Статьи раздела «Теория» — по одной на каждую тему курса.

Разметка тела статьи (её разбирает app/theory.py):
    ## Заголовок раздела
    обычный абзац; `код` внутри строки и **жирный** текст
    - пункт списка
    > Совет или предупреждение
    ```sql chinook        — пример, который выполняется на базе Chinook
    ```sql sakila         — пример на базе Sakila
    ```sql cinema         — пример на базе «Кинотеатр»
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
    {
        "slug": "conditions-nulls",
        "title": "Условия, пропуски и операции над множествами",
        "summary": "CASE для категорий и сводных таблиц, COALESCE и NULL, анти-соединение, INTERSECT и EXCEPT.",
        "topics": ["conditions"],
        "body": """
## CASE: условие внутри запроса
`CASE` возвращает значение в зависимости от условий и работает как цепочка «если — иначе если — иначе». Условия проверяются сверху вниз, срабатывает первое подходящее, поэтому порядок веток важен.
```sql chinook
SELECT CASE
         WHEN Total < 2 THEN 'мелкий'
         WHEN Total < 10 THEN 'средний'
         ELSE 'крупный'
       END AS SizeLabel,
       COUNT(*) AS Invoices
FROM invoices
GROUP BY SizeLabel
ORDER BY Invoices DESC;
```
> Если ни одна ветка не подошла, а `ELSE` нет, `CASE` вернёт `NULL`. Лучше всегда писать `ELSE`.

## Сводная таблица через условную агрегацию
Чтобы превратить значения в столбцы, внутрь агрегатной функции ставят `CASE`: каждая сумма считает только «свои» строки. Так строится отчёт «в разрезе» без специальных команд.
```sql cinema
SELECT c.name AS cinema,
       SUM(CASE WHEN se.seat_type = 'standard' THEN 1 ELSE 0 END) AS standard,
       SUM(CASE WHEN se.seat_type = 'vip' THEN 1 ELSE 0 END) AS vip,
       SUM(CASE WHEN se.seat_type = 'sofa' THEN 1 ELSE 0 END) AS sofa
FROM tickets AS t
JOIN seats AS se ON se.seat_id = t.seat_id
JOIN halls AS h ON h.hall_id = se.hall_id
JOIN cinemas AS c ON c.cinema_id = h.cinema_id
WHERE t.status = 'paid'
GROUP BY c.cinema_id, c.name
ORDER BY cinema;
```

## NULL и COALESCE
`NULL` означает «значение неизвестно». Любое сравнение с ним (`=`, `<>`, `>`) даёт не «истину», а `NULL`, поэтому строка отбрасывается в `WHERE`. Агрегаты `SUM`, `AVG`, `MAX` пропускают `NULL`, а `COUNT(столбец)` их не считает — в отличие от `COUNT(*)`.
`COALESCE(a, b, …)` возвращает первый аргумент, который не равен `NULL`. Им заменяют пропуски на понятный текст или число.
```sql chinook
SELECT CustomerId, FirstName, LastName,
       COALESCE(Company, 'Частное лицо') AS CompanyName
FROM customers
WHERE Country = 'Canada'
ORDER BY CustomerId;
```

## Чего нет в данных: анти-соединение
Найти строки, у которых нет пары в другой таблице, можно двумя способами — результат одинаковый:
- `LEFT JOIN … WHERE правая.ключ IS NULL` — после внешнего соединения у строк без пары все столбцы правой таблицы пустые;
- `WHERE NOT EXISTS (подзапрос)` — подзапрос проверяет наличие пары для каждой строки.
```sql cinema
SELECT f.film_id, f.title, f.premiere_date
FROM films AS f
LEFT JOIN screenings AS s ON s.film_id = f.film_id
WHERE s.screening_id IS NULL
ORDER BY f.premiere_date;
```
> Не используйте `NOT IN (подзапрос)`, если в подзапросе может оказаться `NULL`: тогда условие не выполнится ни для одной строки.

## INTERSECT и EXCEPT
Как и `UNION`, эти операторы работают с результатами двух запросов с одинаковым числом столбцов и убирают повторы:
- `INTERSECT` — строки, которые есть в обоих результатах;
- `EXCEPT` — строки первого результата, которых нет во втором.
```sql sakila
SELECT a.first_name, a.last_name
FROM actor AS a
JOIN film_actor AS fa ON fa.actor_id = a.actor_id
JOIN film_category AS fc ON fc.film_id = fa.film_id
JOIN category AS c ON c.category_id = fc.category_id
WHERE c.name = 'Music'
INTERSECT
SELECT a.first_name, a.last_name
FROM actor AS a
JOIN film_actor AS fa ON fa.actor_id = a.actor_id
JOIN film_category AS fc ON fc.film_id = fa.film_id
JOIN category AS c ON c.category_id = fc.category_id
WHERE c.name = 'Horror'
ORDER BY last_name, first_name
LIMIT 10;
```
""",
    },
    {
        "slug": "window-functions",
        "title": "Оконные функции",
        "summary": "OVER, PARTITION BY и ORDER BY в окне; RANK, DENSE_RANK и NTILE; LAG и LEAD; доли и нарастающие итоги.",
        "topics": ["windows"],
        "body": """
## Окно вместо группировки
`GROUP BY` превращает группу строк в одну. Оконная функция считает значение по набору строк — «окну», — но каждая строка остаётся в результате. Окно описывается после `OVER`:
- `PARTITION BY` — на какие независимые группы делить строки (как `GROUP BY`, но без схлопывания);
- `ORDER BY` — порядок строк внутри группы, важен для нумерации и накопления.
Пустое окно `OVER ()` — это все строки результата сразу.
```sql chinook
SELECT BillingCountry AS Country,
       ROUND(SUM(Total), 2) AS Revenue,
       ROUND(100.0 * SUM(Total) / SUM(SUM(Total)) OVER (), 2) AS SharePct
FROM invoices
GROUP BY BillingCountry
ORDER BY Revenue DESC
LIMIT 5;
```
> Окна считаются после `WHERE`, `GROUP BY` и `HAVING`. Поэтому внутри окна можно использовать агрегаты (как `SUM(SUM(Total))` выше), а фильтровать по результату окна — только во внешнем запросе или CTE.

## Нумерация и места
- `ROW_NUMBER()` — 1, 2, 3, … без повторов, даже при одинаковых значениях;
- `RANK()` — одинаковым значениям одинаковое место, следующее пропускается: 1, 2, 2, 4;
- `DENSE_RANK()` — то же, но без пропусков: 1, 2, 2, 3;
- `NTILE(n)` — делит строки на n примерно равных групп: квартили, децили.
```sql sakila
WITH c AS (
    SELECT c.name, COUNT(*) AS films
    FROM category AS c
    JOIN film_category AS fc ON fc.category_id = c.category_id
    GROUP BY c.category_id, c.name
)
SELECT name, films,
       RANK() OVER (ORDER BY films DESC) AS rank_place,
       DENSE_RANK() OVER (ORDER BY films DESC) AS dense_place
FROM c
ORDER BY films DESC, name;
```

## Топ-N в каждой группе
Классическая задача: «три лучших в каждой категории». Нумеруем строки внутри группы через `PARTITION BY`, а затем оставляем нужные места во внешнем запросе.
```sql cinema
WITH sales AS (
    SELECT h.cinema_id, s.film_id, COUNT(*) AS tickets
    FROM tickets AS t
    JOIN screenings AS s ON s.screening_id = t.screening_id
    JOIN halls AS h ON h.hall_id = s.hall_id
    WHERE t.status = 'paid'
    GROUP BY h.cinema_id, s.film_id
), ranked AS (
    SELECT cinema_id, film_id, tickets,
           DENSE_RANK() OVER (PARTITION BY cinema_id ORDER BY tickets DESC) AS place
    FROM sales
)
SELECT c.name AS cinema, r.place, f.title, r.tickets
FROM ranked AS r
JOIN cinemas AS c ON c.cinema_id = r.cinema_id
JOIN films AS f ON f.film_id = r.film_id
WHERE r.place <= 3
ORDER BY cinema, r.place;
```

## Соседние строки: LAG и LEAD
`LAG(столбец)` берёт значение из предыдущей строки окна, `LEAD(столбец)` — из следующей. У первой (или последней) строки соседа нет — получится `NULL`. Так считают изменение «к прошлому периоду».
```sql sakila
WITH m AS (
    SELECT strftime('%Y-%m', payment_date) AS month, SUM(amount) AS revenue
    FROM payment
    GROUP BY month
)
SELECT month, ROUND(revenue, 2) AS revenue,
       ROUND(revenue - LAG(revenue) OVER (ORDER BY month), 2) AS change
FROM m
ORDER BY month;
```

## Нарастающий итог
Если в окне есть `ORDER BY`, агрегат считается от первой строки до текущей: `SUM(x) OVER (ORDER BY день)` — это сумма с начала периода.
```sql cinema
WITH d AS (
    SELECT date(s.starts_at) AS day, SUM(t.price) AS revenue
    FROM tickets AS t
    JOIN screenings AS s ON s.screening_id = t.screening_id
    WHERE t.status = 'paid' AND s.starts_at < '2026-10-08'
    GROUP BY day
)
SELECT day, revenue, SUM(revenue) OVER (ORDER BY day) AS running_total
FROM d
ORDER BY day;
```
""",
    },
    {
        "slug": "recursive-cte",
        "title": "Рекурсивные запросы и иерархии",
        "summary": "Самосоединение, WITH RECURSIVE для деревьев подчинения, пути в иерархии и генерация календаря без пропусков.",
        "topics": ["recursion"],
        "body": """
## Иерархия в одной таблице
Структура подчинения обычно хранится в самой таблице сотрудников: у каждого есть ссылка на начальника (`ReportsTo` в Chinook, `manager_id` в «Кинотеатре»). Прямого начальника находит самосоединение — таблица соединяется сама с собой под двумя псевдонимами.
```sql cinema
SELECT e.employee_id, e.last_name, e.position, m.last_name AS manager
FROM employees AS e
LEFT JOIN employees AS m ON m.employee_id = e.manager_id
ORDER BY e.employee_id
LIMIT 8;
```
Но так видно только один уровень. Чтобы пройти всю цепочку вниз или вверх, нужен рекурсивный запрос.

## Как устроен WITH RECURSIVE
Рекурсивный CTE состоит из двух частей, соединённых `UNION ALL`:
- **стартовая часть** — строки, с которых начинаем (например, руководитель без начальника);
- **рекурсивная часть** — запрос, который ссылается на сам CTE и находит следующий уровень.
SQLite повторяет рекурсивную часть, пока она возвращает новые строки. Счётчик уровня или путь удобно накапливать в отдельных столбцах.
```sql chinook
WITH RECURSIVE chain(EmployeeId, FullName, Level) AS (
    SELECT EmployeeId, FirstName || ' ' || LastName, 0
    FROM employees
    WHERE ReportsTo IS NULL
    UNION ALL
    SELECT e.EmployeeId, e.FirstName || ' ' || e.LastName, c.Level + 1
    FROM employees AS e
    JOIN chain AS c ON e.ReportsTo = c.EmployeeId
)
SELECT EmployeeId, FullName, Level
FROM chain
ORDER BY Level, EmployeeId;
```
> Рекурсия обязательно должна останавливаться. В иерархии это происходит само — у сотрудников нижнего уровня нет подчинённых. В генераторах ставьте условие в `WHERE` рекурсивной части.

## Путь в дереве
Склеивая имена на каждом шаге, получаем путь от корня до сотрудника — удобно для оргструктуры.
```sql cinema
WITH RECURSIVE p(employee_id, path) AS (
    SELECT employee_id, last_name FROM employees WHERE manager_id IS NULL
    UNION ALL
    SELECT e.employee_id, p.path || ' > ' || e.last_name
    FROM employees AS e
    JOIN p ON e.manager_id = p.employee_id
)
SELECT employee_id, path
FROM p
ORDER BY employee_id;
```

## Календарь без пропусков
Если в какой-то день не было продаж, `GROUP BY` просто не покажет этот день. Рекурсивный CTE генерирует все даты подряд, а `LEFT JOIN` с данными ставит 0 в пустые дни.
```sql sakila
WITH RECURSIVE days(day) AS (
    SELECT '2005-05-20'
    UNION ALL
    SELECT date(day, '+1 day') FROM days WHERE day < '2005-05-31'
)
SELECT d.day, COUNT(r.rental_id) AS rentals
FROM days AS d
LEFT JOIN rental AS r ON date(r.rental_date) = d.day
GROUP BY d.day
ORDER BY d.day;
```
Тем же приёмом строят ряды чисел, сетки цен и списки месяцев.
""",
    },
    {
        "slug": "schema-design",
        "title": "Проектирование: ключи, ограничения, индексы, представления",
        "summary": "Нормальные формы, PRIMARY KEY, FOREIGN KEY, CHECK и UNIQUE, индексы, представления, UPSERT и транзакции.",
        "topics": ["design"],
        "body": """
## Нормализация в двух словах
Цель нормализации — хранить каждый факт один раз, чтобы при изменении не пришлось править несколько мест.
- **1НФ** — в ячейке одно значение: не «Драма, Комедия», а отдельная строка на каждый жанр.
- **2НФ** — каждый неключевой столбец зависит от всего ключа, а не от его части. Например, в связке `film_genres (film_id, genre_id)` нет названия фильма: оно зависит только от `film_id` и лежит в `films`.
- **3НФ** — нет зависимостей неключевых столбцов друг от друга. Город кинотеатра хранится в `cinemas`, а не повторяется в каждом зале и сеансе.
База «Кинотеатр» в этом тренажёре спроектирована именно так: связи «многие ко многим» (фильмы и жанры) вынесены в отдельную таблицу, а справочники (жанры, уровни лояльности) — в свои таблицы.

## Ключи и ограничения
- `PRIMARY KEY` — идентификатор строки; бывает составным: `PRIMARY KEY (film_id, genre_id)`;
- `REFERENCES таблица(столбец)` — внешний ключ: нельзя сослаться на несуществующую строку;
- `UNIQUE` — запрет повторов, в том числе по нескольким столбцам;
- `CHECK (условие)` — правило для значения;
- `NOT NULL` и `DEFAULT` — обязательность и значение по умолчанию.
Описание таблиц хранится в самой базе, в служебной таблице `sqlite_master`, — вместе со всеми ограничениями:
```sql cinema
SELECT name, sql
FROM sqlite_master
WHERE type = 'table' AND name = 'tickets';
```
В «Кинотеатре» ограничение `UNIQUE (screening_id, seat_id)` в таблице `tickets` гарантирует, что одно место на сеанс не продадут дважды — даже если ошибётся приложение.

## Индексы
Индекс — отсортированная копия столбцов с указателями на строки. Он ускоряет поиск, соединения и сортировку, но занимает место и замедляет вставку. Индексы ставят на внешние ключи и столбцы, по которым часто фильтруют.
```sql
CREATE INDEX idx_invoices_country ON invoices (BillingCountry);
```
Использует ли запрос индекс, показывает план выполнения:
```sql chinook
EXPLAIN QUERY PLAN
SELECT * FROM invoices WHERE CustomerId = 5;
```

## Представления
Представление (`VIEW`) — сохранённый запрос с именем. Данные в нём не хранятся, при каждом обращении запрос выполняется заново. Представления прячут сложные соединения и дают готовые «витрины» для отчётов.
```sql
CREATE VIEW customer_revenue AS
SELECT CustomerId, ROUND(SUM(Total), 2) AS Revenue
FROM invoices
GROUP BY CustomerId;
```

## UPSERT: вставить или обновить
Если вставка нарушает `PRIMARY KEY` или `UNIQUE`, команда падает. `ON CONFLICT` говорит, что делать вместо ошибки: пропустить строку (`DO NOTHING`) или обновить существующую (`DO UPDATE`). Псевдоним `excluded` обозначает строку, которую пытались вставить.
```sql
INSERT INTO reviews (film_id, customer_id, rating, created_at)
VALUES (7, 2, 10, '2026-12-01 12:00:00')
ON CONFLICT (film_id, customer_id) DO UPDATE SET
    rating = excluded.rating,
    created_at = excluded.created_at;
```

## Транзакции
Транзакция — группа команд, которая выполняется целиком или не выполняется вовсе. Продажа нескольких мест, перевод денег, сохранение заказа с позициями — всё это делают внутри `BEGIN … COMMIT`. При ошибке или по `ROLLBACK` база возвращается к состоянию до `BEGIN`.
```sql
BEGIN;
INSERT INTO tickets (screening_id, seat_id, customer_id, price, sold_at, status)
VALUES (2314, 687, 15, 1400, '2026-11-30 20:00:00', 'paid'),
       (2314, 688, 15, 1400, '2026-11-30 20:00:00', 'paid');
COMMIT;
```
Свойства транзакций описывают аббревиатурой ACID: атомарность, согласованность, изоляция и долговечность.
""",
    },
]
