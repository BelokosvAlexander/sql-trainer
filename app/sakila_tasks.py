"""Задания на второй учебной базе — Sakila (сеть пунктов проката DVD).

Темы повторяют курс на Chinook, но данные другие: фильмы и актёры,
копии дисков в двух магазинах, аренды, возвраты и платежи. Задания с
kind = "modify" выполняются на временной копии Sakila в памяти.
"""

SAKILA_TOPICS = [
    (
        "sakila-basics",
        "Основы SELECT",
        "Фильтрация по нескольким условиям, LIKE, сортировка и флаги на каталоге фильмов и клиентов.",
        1001,
    ),
    (
        "sakila-joins",
        "Соединения и агрегация",
        "JOIN через таблицы-связки, цепочка соединений до страны, LEFT JOIN, GROUP BY и HAVING.",
        1002,
    ),
    (
        "sakila-advanced",
        "Подзапросы и оконные функции",
        "CTE, сравнение со средним по группе, ROW_NUMBER по магазинам и нарастающий итог.",
        1003,
    ),
    (
        "sakila-text-dates",
        "Текст, даты и NULL",
        "Даты аренды и возврата, JULIANDAY, невозвращённые диски и оформление строк.",
        1004,
    ),
    (
        "sakila-sales",
        "Аналитика проката",
        "Выручка по категориям и сотрудникам, самые популярные фильмы — длинные цепочки JOIN.",
        1005,
    ),
    (
        "sakila-set-subqueries",
        "Объединения и подзапросы",
        "UNION ALL, NOT EXISTS с соединением внутри и подзапрос в FROM.",
        1006,
    ),
    (
        "sakila-functions",
        "Функции и пагинация",
        "CASE для групп, LIMIT с OFFSET и подсчёт элементов в строке через LENGTH и REPLACE.",
        1007,
    ),
    (
        "sakila-modify",
        "Изменение данных (песочница)",
        "INSERT, UPDATE с подзапросом, DELETE с NOT EXISTS, CREATE TABLE и INSERT … SELECT на копии Sakila.",
        1008,
    ),
]

SANDBOX_STARTER = "-- Изменения выполняются на временной копии базы Sakila\n"

SAKILA_TASKS = [
    # ------------------------------------------------------------------ basics
    {
        "topic": "sakila-basics",
        "slug": "sakila-long-pg13",
        "title": "Длинные фильмы с рейтингом PG-13",
        "prompt": (
            "Выведите фильмы с рейтингом 'PG-13' длительностью больше 170 минут. "
            "Столбцы: film_id, title, length, rental_rate. Сортировка: length по "
            "убыванию, затем title по возрастанию."
        ),
        "hint": (
            "Два условия объединяются через AND: rating = 'PG-13' AND length > 170. "
            "Длительность в минутах хранится в столбце length."
        ),
        "starter": "SELECT film_id, title, length, rental_rate\nFROM film;",
        "solution": (
            "SELECT film_id, title, length, rental_rate\n"
            "FROM film\n"
            "WHERE rating = 'PG-13' AND length > 170\n"
            "ORDER BY length DESC, title ASC;"
        ),
        "position": 1,
        "expected_columns": ["film_id", "title", "length", "rental_rate"],
        "tables": ["film"],
        "expected_rows": 31,
    },
    {
        "topic": "sakila-basics",
        "slug": "sakila-cheap-expensive",
        "title": "Дешёвый прокат, дорогая замена",
        "prompt": (
            "Найдите фильмы, прокат которых стоит 0.99, а стоимость замены диска "
            "(replacement_cost) не меньше 29. Столбцы: title, rental_rate, "
            "replacement_cost. Сортировка: replacement_cost по убыванию, затем title."
        ),
        "hint": (
            "Цена проката — rental_rate, стоимость замены — replacement_cost. "
            "Для «не меньше» используйте оператор >=."
        ),
        "starter": "SELECT title, rental_rate, replacement_cost\nFROM film;",
        "solution": (
            "SELECT title, rental_rate, replacement_cost\n"
            "FROM film\n"
            "WHERE rental_rate = 0.99 AND replacement_cost >= 29\n"
            "ORDER BY replacement_cost DESC, title ASC;"
        ),
        "position": 2,
        "expected_columns": ["title", "rental_rate", "replacement_cost"],
        "tables": ["film"],
        "expected_rows": 22,
    },
    {
        "topic": "sakila-basics",
        "slug": "sakila-actors-son",
        "title": "Актёры с фамилией на -SON",
        "prompt": (
            "Выведите актёров, чья фамилия заканчивается на SON. Столбцы: actor_id, "
            "first_name, last_name. Сортировка: last_name, first_name, actor_id по "
            "возрастанию."
        ),
        "hint": (
            "Знак % в шаблоне LIKE означает любое количество символов, поэтому "
            "окончание на SON — это '%SON'. Имена в Sakila записаны заглавными буквами."
        ),
        "starter": "SELECT actor_id, first_name, last_name\nFROM actor;",
        "solution": (
            "SELECT actor_id, first_name, last_name\n"
            "FROM actor\n"
            "WHERE last_name LIKE '%SON'\n"
            "ORDER BY last_name ASC, first_name ASC, actor_id ASC;"
        ),
        "position": 3,
        "expected_columns": ["actor_id", "first_name", "last_name"],
        "tables": ["actor"],
        "expected_rows": 9,
    },
    {
        "topic": "sakila-basics",
        "slug": "sakila-inactive-customers",
        "title": "Неактивные клиенты",
        "prompt": (
            "Выведите клиентов, у которых флаг active равен 0. Столбцы: customer_id, "
            "first_name, last_name, email, store_id. Сортировка: last_name, "
            "first_name, customer_id по возрастанию."
        ),
        "hint": (
            "Флаг active хранит 1 у активных клиентов и 0 у неактивных. "
            "Достаточно условия WHERE active = 0."
        ),
        "starter": (
            "SELECT customer_id, first_name, last_name, email, store_id\n"
            "FROM customer;"
        ),
        "solution": (
            "SELECT customer_id, first_name, last_name, email, store_id\n"
            "FROM customer\n"
            "WHERE active = 0\n"
            "ORDER BY last_name ASC, first_name ASC, customer_id ASC;"
        ),
        "position": 4,
        "expected_columns": ["customer_id", "first_name", "last_name", "email", "store_id"],
        "tables": ["customer"],
        "expected_rows": 15,
    },
    # ------------------------------------------------------------------- joins
    {
        "topic": "sakila-joins",
        "slug": "sakila-films-per-category",
        "title": "Сколько фильмов в каждой категории",
        "prompt": (
            "Посчитайте число фильмов в каждой категории. Столбцы: category "
            "(название категории) и film_count. Сортировка: film_count по убыванию, "
            "затем category по возрастанию."
        ),
        "hint": (
            "Фильмы и категории связаны через таблицу film_category. Соедините "
            "category с film_category и сгруппируйте по категории."
        ),
        "starter": (
            "SELECT c.name AS category, COUNT(*) AS film_count\n"
            "FROM category AS c\n"
            "JOIN film_category AS fc ON ...\n"
            "GROUP BY ...;"
        ),
        "solution": (
            "SELECT c.name AS category, COUNT(*) AS film_count\n"
            "FROM category AS c\n"
            "JOIN film_category AS fc ON fc.category_id = c.category_id\n"
            "GROUP BY c.category_id, c.name\n"
            "ORDER BY film_count DESC, category ASC;"
        ),
        "position": 1,
        "expected_columns": ["category", "film_count"],
        "tables": ["category", "film_category"],
        "expected_rows": 16,
    },
    {
        "topic": "sakila-joins",
        "slug": "sakila-busy-actors",
        "title": "Самые занятые актёры",
        "prompt": (
            "Найдите актёров, снявшихся не менее чем в 35 фильмах. Столбцы: actor_id, "
            "first_name, last_name, film_count. Сортировка: film_count по убыванию, "
            "затем actor_id по возрастанию."
        ),
        "hint": (
            "Связь актёров и фильмов — таблица film_actor. После GROUP BY "
            "отфильтруйте группы условием HAVING COUNT(*) >= 35."
        ),
        "starter": (
            "SELECT a.actor_id, a.first_name, a.last_name, COUNT(*) AS film_count\n"
            "FROM actor AS a\n"
            "JOIN film_actor AS fa ON ...\n"
            "GROUP BY ...;"
        ),
        "solution": (
            "SELECT a.actor_id, a.first_name, a.last_name, COUNT(*) AS film_count\n"
            "FROM actor AS a\n"
            "JOIN film_actor AS fa ON fa.actor_id = a.actor_id\n"
            "GROUP BY a.actor_id, a.first_name, a.last_name\n"
            "HAVING COUNT(*) >= 35\n"
            "ORDER BY film_count DESC, a.actor_id ASC;"
        ),
        "position": 2,
        "expected_columns": ["actor_id", "first_name", "last_name", "film_count"],
        "tables": ["actor", "film_actor"],
        "expected_rows": 12,
    },
    {
        "topic": "sakila-joins",
        "slug": "sakila-customers-by-country",
        "title": "Клиенты по странам",
        "prompt": (
            "Посчитайте клиентов в каждой стране и оставьте страны, где их не меньше "
            "20. Столбцы: country, customer_count. Сортировка: customer_count по "
            "убыванию, затем country по возрастанию."
        ),
        "hint": (
            "Страна клиента хранится не в таблице customer, а через цепочку: "
            "customer → address → city → country. Нужны три JOIN подряд, затем "
            "GROUP BY по стране и HAVING."
        ),
        "starter": (
            "SELECT co.country, COUNT(*) AS customer_count\n"
            "FROM customer AS cu\n"
            "JOIN address AS a ON ...\n"
            "JOIN city AS ci ON ...\n"
            "JOIN country AS co ON ...\n"
            "GROUP BY ...;"
        ),
        "solution": (
            "SELECT co.country, COUNT(*) AS customer_count\n"
            "FROM customer AS cu\n"
            "JOIN address AS a ON a.address_id = cu.address_id\n"
            "JOIN city AS ci ON ci.city_id = a.city_id\n"
            "JOIN country AS co ON co.country_id = ci.country_id\n"
            "GROUP BY co.country_id, co.country\n"
            "HAVING COUNT(*) >= 20\n"
            "ORDER BY customer_count DESC, co.country ASC;"
        ),
        "position": 3,
        "expected_columns": ["country", "customer_count"],
        "tables": ["customer", "address", "city", "country"],
        "expected_rows": 8,
    },
    {
        "topic": "sakila-joins",
        "slug": "sakila-films-not-in-stock",
        "title": "Фильмы, которых нет на полках",
        "prompt": (
            "Найдите фильмы, у которых нет ни одной копии в таблице inventory. "
            "Столбцы: film_id, title. Сортировка: film_id по возрастанию."
        ),
        "hint": (
            "LEFT JOIN сохраняет все фильмы; у фильмов без копий столбцы inventory "
            "будут NULL. Отфильтруйте их условием WHERE i.inventory_id IS NULL."
        ),
        "starter": (
            "SELECT f.film_id, f.title\n"
            "FROM film AS f\n"
            "LEFT JOIN inventory AS i ON ...;"
        ),
        "solution": (
            "SELECT f.film_id, f.title\n"
            "FROM film AS f\n"
            "LEFT JOIN inventory AS i ON i.film_id = f.film_id\n"
            "WHERE i.inventory_id IS NULL\n"
            "ORDER BY f.film_id ASC;"
        ),
        "position": 4,
        "expected_columns": ["film_id", "title"],
        "tables": ["film", "inventory"],
        "expected_rows": 42,
    },
    # ---------------------------------------------------------------- advanced
    {
        "topic": "sakila-advanced",
        "slug": "sakila-action-above-average",
        "title": "Боевики длиннее среднего боевика",
        "prompt": (
            "Среди фильмов категории Action выведите те, что длиннее средней "
            "длительности фильмов этой же категории. Столбцы: film_id, title, length. "
            "Сортировка: length по убыванию, затем title по возрастанию."
        ),
        "hint": (
            "Удобно сначала собрать боевики в CTE: WITH action AS (SELECT …). "
            "Затем сравните длительность с подзапросом (SELECT AVG(length) FROM action)."
        ),
        "starter": (
            "WITH action AS (\n"
            "    SELECT f.film_id, f.title, f.length\n"
            "    FROM film AS f\n"
            "    JOIN film_category AS fc ON ...\n"
            "    JOIN category AS c ON ...\n"
            "    WHERE c.name = 'Action'\n"
            ")\n"
            "SELECT film_id, title, length\n"
            "FROM action;"
        ),
        "solution": (
            "WITH action AS (\n"
            "    SELECT f.film_id, f.title, f.length\n"
            "    FROM film AS f\n"
            "    JOIN film_category AS fc ON fc.film_id = f.film_id\n"
            "    JOIN category AS c ON c.category_id = fc.category_id\n"
            "    WHERE c.name = 'Action'\n"
            ")\n"
            "SELECT film_id, title, length\n"
            "FROM action\n"
            "WHERE length > (SELECT AVG(length) FROM action)\n"
            "ORDER BY length DESC, title ASC;"
        ),
        "position": 1,
        "expected_columns": ["film_id", "title", "length"],
        "tables": ["film", "film_category", "category"],
        "expected_rows": 30,
    },
    {
        "topic": "sakila-advanced",
        "slug": "sakila-best-customer-per-store",
        "title": "Лучший клиент каждого магазина",
        "prompt": (
            "Для каждого магазина найдите клиента, который заплатил больше всех. "
            "Столбцы: store_id, customer_id, first_name, last_name, total_paid "
            "(сумма платежей, округлённая до 2 знаков). При равенстве сумм выбирайте "
            "меньший customer_id. Сортировка: store_id."
        ),
        "hint": (
            "Посчитайте сумму платежей каждого клиента, затем пронумеруйте клиентов "
            "внутри магазина: ROW_NUMBER() OVER (PARTITION BY store_id ORDER BY "
            "total_paid DESC, customer_id). Оставьте строки с номером 1."
        ),
        "starter": (
            "WITH totals AS (\n"
            "    SELECT c.store_id, c.customer_id, c.first_name, c.last_name,\n"
            "           ROUND(SUM(p.amount), 2) AS total_paid\n"
            "    FROM customer AS c\n"
            "    JOIN payment AS p ON ...\n"
            "    GROUP BY ...\n"
            ")\n"
            "SELECT *\nFROM totals;"
        ),
        "solution": (
            "WITH totals AS (\n"
            "    SELECT c.store_id, c.customer_id, c.first_name, c.last_name,\n"
            "           ROUND(SUM(p.amount), 2) AS total_paid\n"
            "    FROM customer AS c\n"
            "    JOIN payment AS p ON p.customer_id = c.customer_id\n"
            "    GROUP BY c.customer_id\n"
            "), ranked AS (\n"
            "    SELECT *, ROW_NUMBER() OVER (\n"
            "        PARTITION BY store_id ORDER BY total_paid DESC, customer_id\n"
            "    ) AS rn\n"
            "    FROM totals\n"
            ")\n"
            "SELECT store_id, customer_id, first_name, last_name, total_paid\n"
            "FROM ranked\n"
            "WHERE rn = 1\n"
            "ORDER BY store_id;"
        ),
        "position": 2,
        "expected_columns": ["store_id", "customer_id", "first_name", "last_name", "total_paid"],
        "tables": ["customer", "payment"],
        "expected_rows": 2,
    },
    {
        "topic": "sakila-advanced",
        "slug": "sakila-running-revenue",
        "title": "Нарастающая выручка по месяцам",
        "prompt": (
            "Посчитайте выручку проката по месяцам и нарастающий итог. Столбцы: "
            "month (в формате ГГГГ-ММ), revenue и running_total, оба округлены до "
            "2 знаков. Сортировка: month по возрастанию."
        ),
        "hint": (
            "Месяц получается через strftime('%Y-%m', payment_date). Нарастающий итог — "
            "оконная функция SUM(revenue) OVER (ORDER BY month) поверх помесячных сумм."
        ),
        "starter": (
            "WITH monthly AS (\n"
            "    SELECT strftime('%Y-%m', payment_date) AS month,\n"
            "           ROUND(SUM(amount), 2) AS revenue\n"
            "    FROM payment\n"
            "    GROUP BY month\n"
            ")\n"
            "SELECT month, revenue\nFROM monthly;"
        ),
        "solution": (
            "WITH monthly AS (\n"
            "    SELECT strftime('%Y-%m', payment_date) AS month,\n"
            "           ROUND(SUM(amount), 2) AS revenue\n"
            "    FROM payment\n"
            "    GROUP BY month\n"
            ")\n"
            "SELECT month, revenue,\n"
            "       ROUND(SUM(revenue) OVER (ORDER BY month), 2) AS running_total\n"
            "FROM monthly\n"
            "ORDER BY month;"
        ),
        "position": 3,
        "expected_columns": ["month", "revenue", "running_total"],
        "tables": ["payment"],
        "expected_rows": 5,
    },
    # -------------------------------------------------------------- text-dates
    {
        "topic": "sakila-text-dates",
        "slug": "sakila-rental-days",
        "title": "Сколько дней длилась аренда",
        "prompt": (
            "Для клиента с customer_id = 1 выведите все его аренды. Столбцы: "
            "rental_id, title (название фильма), rental_day (дата аренды без времени) "
            "и days — сколько дней прошло от аренды до возврата, округлено до 1 знака. "
            "Сортировка: rental_date, затем rental_id."
        ),
        "hint": (
            "Фильм находится через цепочку rental → inventory → film. Дату без времени "
            "даёт date(rental_date), а разницу в днях — julianday(return_date) - "
            "julianday(rental_date)."
        ),
        "starter": (
            "SELECT r.rental_id, f.title\n"
            "FROM rental AS r\n"
            "JOIN inventory AS i ON ...\n"
            "JOIN film AS f ON ...\n"
            "WHERE r.customer_id = 1;"
        ),
        "solution": (
            "SELECT r.rental_id, f.title,\n"
            "       date(r.rental_date) AS rental_day,\n"
            "       ROUND(julianday(r.return_date) - julianday(r.rental_date), 1) AS days\n"
            "FROM rental AS r\n"
            "JOIN inventory AS i ON i.inventory_id = r.inventory_id\n"
            "JOIN film AS f ON f.film_id = i.film_id\n"
            "WHERE r.customer_id = 1\n"
            "ORDER BY r.rental_date, r.rental_id;"
        ),
        "position": 1,
        "expected_columns": ["rental_id", "title", "rental_day", "days"],
        "tables": ["rental", "inventory", "film"],
        "expected_rows": 32,
    },
    {
        "topic": "sakila-text-dates",
        "slug": "sakila-not-returned",
        "title": "Кто не вернул диски",
        "prompt": (
            "Найдите клиентов, у которых не меньше двух невозвращённых дисков "
            "(return_date не заполнена). Столбцы: customer_id, customer_name (имя и "
            "фамилия через пробел), not_returned. Сортировка: not_returned по "
            "убыванию, затем customer_id."
        ),
        "hint": (
            "Невозвращённая аренда — это return_date IS NULL (сравнение = NULL не "
            "работает). Имя склеивается оператором ||: first_name || ' ' || last_name."
        ),
        "starter": (
            "SELECT c.customer_id,\n"
            "       c.first_name || ' ' || c.last_name AS customer_name\n"
            "FROM rental AS r\n"
            "JOIN customer AS c ON ...;"
        ),
        "solution": (
            "SELECT c.customer_id,\n"
            "       c.first_name || ' ' || c.last_name AS customer_name,\n"
            "       COUNT(*) AS not_returned\n"
            "FROM rental AS r\n"
            "JOIN customer AS c ON c.customer_id = r.customer_id\n"
            "WHERE r.return_date IS NULL\n"
            "GROUP BY c.customer_id\n"
            "HAVING COUNT(*) >= 2\n"
            "ORDER BY not_returned DESC, c.customer_id;"
        ),
        "position": 2,
        "expected_columns": ["customer_id", "customer_name", "not_returned"],
        "tables": ["rental", "customer"],
        "expected_rows": 23,
    },
    {
        "topic": "sakila-text-dates",
        "slug": "sakila-pretty-names",
        "title": "Имена с заглавной буквы",
        "prompt": (
            "Имена в Sakila записаны ЗАГЛАВНЫМИ буквами. Для клиентов магазина 2 с "
            "фамилией на A выведите customer_id, full_name в виде «Mary Smith» "
            "(первая буква заглавная, остальные строчные) и email строчными буквами. "
            "Сортировка: last_name, first_name, customer_id."
        ),
        "hint": (
            "Первая буква — substr(first_name, 1, 1), остальные — "
            "lower(substr(first_name, 2)). То же для фамилии; части склейте через ||."
        ),
        "starter": (
            "SELECT customer_id, first_name, last_name, email\n"
            "FROM customer\n"
            "WHERE store_id = 2 AND last_name LIKE 'A%';"
        ),
        "solution": (
            "SELECT customer_id,\n"
            "       substr(first_name, 1, 1) || lower(substr(first_name, 2)) || ' ' ||\n"
            "       substr(last_name, 1, 1) || lower(substr(last_name, 2)) AS full_name,\n"
            "       lower(email) AS email\n"
            "FROM customer\n"
            "WHERE store_id = 2 AND last_name LIKE 'A%'\n"
            "ORDER BY last_name, first_name, customer_id;"
        ),
        "position": 3,
        "expected_columns": ["customer_id", "full_name", "email"],
        "tables": ["customer"],
        "expected_rows": 7,
    },
    # ------------------------------------------------------------------- sales
    {
        "topic": "sakila-sales",
        "slug": "sakila-revenue-by-category",
        "title": "Выручка по категориям",
        "prompt": (
            "Посчитайте выручку от проката по категориям фильмов. Столбцы: category "
            "и revenue (сумма платежей, округлена до 2 знаков). Сортировка: revenue "
            "по убыванию, затем category."
        ),
        "hint": (
            "Путь от платежа к категории: payment → rental → inventory → "
            "film_category → category. Таблица film для этого не нужна."
        ),
        "starter": (
            "SELECT c.name AS category, ROUND(SUM(p.amount), 2) AS revenue\n"
            "FROM payment AS p\n"
            "JOIN rental AS r ON ...\n"
            "JOIN inventory AS i ON ...\n"
            "JOIN film_category AS fc ON ...\n"
            "JOIN category AS c ON ...\n"
            "GROUP BY ...;"
        ),
        "solution": (
            "SELECT c.name AS category, ROUND(SUM(p.amount), 2) AS revenue\n"
            "FROM payment AS p\n"
            "JOIN rental AS r ON r.rental_id = p.rental_id\n"
            "JOIN inventory AS i ON i.inventory_id = r.inventory_id\n"
            "JOIN film_category AS fc ON fc.film_id = i.film_id\n"
            "JOIN category AS c ON c.category_id = fc.category_id\n"
            "GROUP BY c.category_id, c.name\n"
            "ORDER BY revenue DESC, category;"
        ),
        "position": 1,
        "expected_columns": ["category", "revenue"],
        "tables": ["payment", "rental", "inventory", "film_category", "category"],
        "expected_rows": 16,
    },
    {
        "topic": "sakila-sales",
        "slug": "sakila-staff-monthly",
        "title": "Работа сотрудников по месяцам",
        "prompt": (
            "Для каждого сотрудника и месяца посчитайте число принятых платежей и их "
            "сумму. Столбцы: staff_name (имя сотрудника), month (ГГГГ-ММ), payments, "
            "revenue (округлено до 2 знаков). Сортировка: month, затем staff_name."
        ),
        "hint": (
            "Соедините payment со staff по staff_id и группируйте сразу по двум "
            "признакам: сотруднику и strftime('%Y-%m', payment_date)."
        ),
        "starter": (
            "SELECT s.first_name AS staff_name,\n"
            "       strftime('%Y-%m', p.payment_date) AS month\n"
            "FROM payment AS p\n"
            "JOIN staff AS s ON ...;"
        ),
        "solution": (
            "SELECT s.first_name AS staff_name,\n"
            "       strftime('%Y-%m', p.payment_date) AS month,\n"
            "       COUNT(*) AS payments,\n"
            "       ROUND(SUM(p.amount), 2) AS revenue\n"
            "FROM payment AS p\n"
            "JOIN staff AS s ON s.staff_id = p.staff_id\n"
            "GROUP BY s.staff_id, month\n"
            "ORDER BY month, staff_name;"
        ),
        "position": 2,
        "expected_columns": ["staff_name", "month", "payments", "revenue"],
        "tables": ["payment", "staff"],
        "expected_rows": 10,
    },
    {
        "topic": "sakila-sales",
        "slug": "sakila-top-rented-films",
        "title": "Десять самых популярных фильмов",
        "prompt": (
            "Выведите 10 фильмов, которые брали в прокат чаще всего. Столбцы: title, "
            "rentals (число аренд). Сортировка: rentals по убыванию, при равенстве — "
            "title по возрастанию."
        ),
        "hint": (
            "Аренда ссылается на копию диска (inventory), а копия — на фильм. "
            "Сгруппируйте по фильму, отсортируйте и ограничьте результат LIMIT 10."
        ),
        "starter": (
            "SELECT f.title, COUNT(*) AS rentals\n"
            "FROM rental AS r\n"
            "JOIN inventory AS i ON ...\n"
            "JOIN film AS f ON ...\n"
            "GROUP BY ...;"
        ),
        "solution": (
            "SELECT f.title, COUNT(*) AS rentals\n"
            "FROM rental AS r\n"
            "JOIN inventory AS i ON i.inventory_id = r.inventory_id\n"
            "JOIN film AS f ON f.film_id = i.film_id\n"
            "GROUP BY f.film_id, f.title\n"
            "ORDER BY rentals DESC, f.title ASC\n"
            "LIMIT 10;"
        ),
        "position": 3,
        "expected_columns": ["title", "rentals"],
        "tables": ["rental", "inventory", "film"],
        "expected_rows": 10,
    },
    # ---------------------------------------------------------- set-subqueries
    {
        "topic": "sakila-set-subqueries",
        "slug": "sakila-davis-union",
        "title": "Все Дэвисы: актёры и клиенты",
        "prompt": (
            "Одним запросом выведите и актёров, и клиентов с фамилией DAVIS. Столбцы: "
            "role ('actor' или 'customer'), person_id (actor_id или customer_id), "
            "first_name, last_name. Сортировка: role, затем person_id."
        ),
        "hint": (
            "Два SELECT с одинаковым набором столбцов склеиваются через UNION ALL. "
            "Роль задаётся константой: SELECT 'actor' AS role, actor_id AS person_id, … "
            "ORDER BY пишется один раз в самом конце."
        ),
        "starter": (
            "SELECT 'actor' AS role, actor_id AS person_id, first_name, last_name\n"
            "FROM actor\n"
            "WHERE last_name = 'DAVIS';"
        ),
        "solution": (
            "SELECT 'actor' AS role, actor_id AS person_id, first_name, last_name\n"
            "FROM actor\n"
            "WHERE last_name = 'DAVIS'\n"
            "UNION ALL\n"
            "SELECT 'customer', customer_id, first_name, last_name\n"
            "FROM customer\n"
            "WHERE last_name = 'DAVIS'\n"
            "ORDER BY role, person_id;"
        ),
        "position": 1,
        "expected_columns": ["role", "person_id", "first_name", "last_name"],
        "tables": ["actor", "customer"],
        "expected_rows": 4,
    },
    {
        "topic": "sakila-set-subqueries",
        "slug": "sakila-no-horror-actors",
        "title": "Актёры, не снимавшиеся в ужасах",
        "prompt": (
            "Найдите актёров, у которых нет ни одного фильма категории Horror. "
            "Столбцы: actor_id, first_name, last_name. Сортировка: actor_id."
        ),
        "hint": (
            "Используйте WHERE NOT EXISTS (SELECT 1 FROM film_actor … JOIN "
            "film_category … JOIN category … WHERE fa.actor_id = a.actor_id AND "
            "c.name = 'Horror'). Подзапрос связан с внешним по actor_id."
        ),
        "starter": (
            "SELECT a.actor_id, a.first_name, a.last_name\n"
            "FROM actor AS a\n"
            "WHERE NOT EXISTS (\n"
            "    SELECT 1\n"
            "    FROM film_actor AS fa\n"
            "    ...\n"
            ");"
        ),
        "solution": (
            "SELECT a.actor_id, a.first_name, a.last_name\n"
            "FROM actor AS a\n"
            "WHERE NOT EXISTS (\n"
            "    SELECT 1\n"
            "    FROM film_actor AS fa\n"
            "    JOIN film_category AS fc ON fc.film_id = fa.film_id\n"
            "    JOIN category AS c ON c.category_id = fc.category_id\n"
            "    WHERE fa.actor_id = a.actor_id AND c.name = 'Horror'\n"
            ")\n"
            "ORDER BY a.actor_id;"
        ),
        "position": 2,
        "expected_columns": ["actor_id", "first_name", "last_name"],
        "tables": ["actor", "film_actor", "film_category", "category"],
        "expected_rows": 44,
    },
    {
        "topic": "sakila-set-subqueries",
        "slug": "sakila-store-avg-check",
        "title": "Средние траты клиентов по магазинам",
        "prompt": (
            "Сначала посчитайте, сколько всего заплатил каждый клиент, затем по этим "
            "суммам для каждого магазина найдите среднее и максимум. Столбцы: "
            "store_id, avg_total, max_total (оба округлены до 2 знаков). "
            "Сортировка: store_id."
        ),
        "hint": (
            "Это подзапрос в FROM: внутренний SELECT группирует платежи по клиенту, "
            "внешний — по магазину. У подзапроса в FROM должен быть псевдоним."
        ),
        "starter": (
            "SELECT store_id\n"
            "FROM (\n"
            "    SELECT c.store_id, SUM(p.amount) AS total\n"
            "    FROM customer AS c\n"
            "    JOIN payment AS p ON ...\n"
            "    GROUP BY ...\n"
            ") AS t;"
        ),
        "solution": (
            "SELECT store_id,\n"
            "       ROUND(AVG(total), 2) AS avg_total,\n"
            "       ROUND(MAX(total), 2) AS max_total\n"
            "FROM (\n"
            "    SELECT c.store_id, SUM(p.amount) AS total\n"
            "    FROM customer AS c\n"
            "    JOIN payment AS p ON p.customer_id = c.customer_id\n"
            "    GROUP BY c.customer_id\n"
            ") AS t\n"
            "GROUP BY store_id\n"
            "ORDER BY store_id;"
        ),
        "position": 3,
        "expected_columns": ["store_id", "avg_total", "max_total"],
        "tables": ["customer", "payment"],
        "expected_rows": 2,
    },
    # --------------------------------------------------------------- functions
    {
        "topic": "sakila-functions",
        "slug": "sakila-length-groups",
        "title": "Короткие, средние и длинные фильмы",
        "prompt": (
            "Разбейте фильмы на группы по длительности: 'короткий' (меньше 60 минут), "
            "'средний' (от 60 до 119) и 'длинный' (120 и больше). Столбцы: "
            "length_group, film_count. Порядок строк: короткий, средний, длинный."
        ),
        "hint": (
            "Группа задаётся выражением CASE WHEN length < 60 THEN 'короткий' WHEN "
            "length < 120 THEN 'средний' ELSE 'длинный' END. Чтобы получить нужный "
            "порядок, отсортируйте группы по MIN(length)."
        ),
        "starter": (
            "SELECT CASE\n"
            "           WHEN length < 60 THEN 'короткий'\n"
            "           ...\n"
            "       END AS length_group\n"
            "FROM film;"
        ),
        "solution": (
            "SELECT CASE\n"
            "           WHEN length < 60 THEN 'короткий'\n"
            "           WHEN length < 120 THEN 'средний'\n"
            "           ELSE 'длинный'\n"
            "       END AS length_group,\n"
            "       COUNT(*) AS film_count\n"
            "FROM film\n"
            "GROUP BY length_group\n"
            "ORDER BY MIN(length);"
        ),
        "position": 1,
        "expected_columns": ["length_group", "film_count"],
        "tables": ["film"],
        "expected_rows": 3,
    },
    {
        "topic": "sakila-functions",
        "slug": "sakila-third-page",
        "title": "Третья страница каталога",
        "prompt": (
            "Каталог фильмов показывается по 10 штук на странице в алфавитном порядке "
            "названий. Выведите третью страницу. Столбцы: film_id, title. Сортировка: "
            "title, затем film_id."
        ),
        "hint": (
            "Страница N при размере 10 — это LIMIT 10 OFFSET (N - 1) * 10. Для третьей "
            "страницы пропускаются первые 20 строк."
        ),
        "starter": "SELECT film_id, title\nFROM film\nORDER BY title, film_id;",
        "solution": (
            "SELECT film_id, title\n"
            "FROM film\n"
            "ORDER BY title, film_id\n"
            "LIMIT 10 OFFSET 20;"
        ),
        "position": 2,
        "expected_columns": ["film_id", "title"],
        "tables": ["film"],
        "expected_rows": 10,
    },
    {
        "topic": "sakila-functions",
        "slug": "sakila-feature-count",
        "title": "Сколько бонусов на диске",
        "prompt": (
            "В столбце special_features бонусы диска перечислены через запятую. Для "
            "фильмов с рейтингом 'G' короче 50 минут выведите title, special_features "
            "и feature_count — число бонусов. Сортировка: feature_count по убыванию, "
            "затем title."
        ),
        "hint": (
            "Число запятых = length(s) - length(replace(s, ',', '')). Бонусов на один "
            "больше, чем запятых."
        ),
        "starter": (
            "SELECT title, special_features\n"
            "FROM film\n"
            "WHERE rating = 'G' AND length < 50;"
        ),
        "solution": (
            "SELECT title, special_features,\n"
            "       length(special_features)\n"
            "         - length(replace(special_features, ',', '')) + 1 AS feature_count\n"
            "FROM film\n"
            "WHERE rating = 'G' AND length < 50\n"
            "ORDER BY feature_count DESC, title;"
        ),
        "position": 3,
        "expected_columns": ["title", "special_features", "feature_count"],
        "tables": ["film"],
        "expected_rows": 5,
    },
    # ------------------------------------------------------------------ modify
    {
        "topic": "sakila-modify",
        "slug": "sakila-insert-category",
        "kind": "modify",
        "title": "Новая категория (INSERT)",
        "prompt": (
            "Добавьте в таблицу category новую категорию Anime. category_id не "
            "указывайте — он сгенерируется автоматически. Проверка покажет "
            "категории с category_id больше 14."
        ),
        "hint": (
            "Перечислите в INSERT только столбец name: "
            "INSERT INTO category (name) VALUES ('…');"
        ),
        "starter": SANDBOX_STARTER,
        "solution": "INSERT INTO category (name)\nVALUES ('Anime');",
        "check": (
            "SELECT category_id, name FROM category WHERE category_id > 14 "
            "ORDER BY category_id"
        ),
        "position": 1,
        "expected_columns": ["category_id", "name"],
        "tables": ["category"],
        "expected_rows": 3,
    },
    {
        "topic": "sakila-modify",
        "slug": "sakila-raise-classics",
        "kind": "modify",
        "title": "Подорожание классики (UPDATE)",
        "prompt": (
            "Увеличьте цену проката (rental_rate) на 1.00 у всех фильмов категории "
            "Classics. Остальные фильмы менять нельзя. Проверка покажет среднюю цену "
            "и число фильмов в каждой категории."
        ),
        "hint": (
            "Фильмы нужной категории выбираются подзапросом: UPDATE film SET "
            "rental_rate = rental_rate + 1 WHERE film_id IN (SELECT fc.film_id FROM "
            "film_category AS fc JOIN category AS c … WHERE c.name = 'Classics')."
        ),
        "starter": SANDBOX_STARTER,
        "solution": (
            "UPDATE film\n"
            "SET rental_rate = rental_rate + 1\n"
            "WHERE film_id IN (\n"
            "    SELECT fc.film_id\n"
            "    FROM film_category AS fc\n"
            "    JOIN category AS c ON c.category_id = fc.category_id\n"
            "    WHERE c.name = 'Classics'\n"
            ");"
        ),
        "check": (
            "SELECT c.name AS category, ROUND(AVG(f.rental_rate), 2) AS avg_rate, "
            "COUNT(*) AS films FROM film AS f "
            "JOIN film_category AS fc ON fc.film_id = f.film_id "
            "JOIN category AS c ON c.category_id = fc.category_id "
            "GROUP BY c.category_id ORDER BY c.name"
        ),
        "position": 2,
        "expected_columns": ["category", "avg_rate", "films"],
        "tables": ["film", "film_category", "category"],
        "expected_rows": 16,
    },
    {
        "topic": "sakila-modify",
        "slug": "sakila-delete-idle-copies",
        "kind": "modify",
        "title": "Списать невостребованные копии (DELETE)",
        "prompt": (
            "Удалите из inventory копии дисков, которые ни разу не выдавались в "
            "прокат (по ним нет ни одной записи в rental). Проверка покажет, сколько "
            "копий осталось и сколько среди них никогда не выдавались."
        ),
        "hint": (
            "DELETE FROM inventory WHERE NOT EXISTS (SELECT 1 FROM rental AS r WHERE "
            "r.inventory_id = inventory.inventory_id). Без WHERE удалятся все строки!"
        ),
        "starter": SANDBOX_STARTER,
        "solution": (
            "DELETE FROM inventory\n"
            "WHERE NOT EXISTS (\n"
            "    SELECT 1 FROM rental AS r\n"
            "    WHERE r.inventory_id = inventory.inventory_id\n"
            ");"
        ),
        "check": (
            "SELECT COUNT(*) AS inventory_count, "
            "SUM(NOT EXISTS (SELECT 1 FROM rental AS r "
            "WHERE r.inventory_id = i.inventory_id)) AS never_rented "
            "FROM inventory AS i"
        ),
        "position": 3,
        "expected_columns": ["inventory_count", "never_rented"],
        "tables": ["inventory", "rental"],
        "expected_rows": 1,
    },
    {
        "topic": "sakila-modify",
        "slug": "sakila-vip-table",
        "kind": "modify",
        "title": "Таблица VIP-клиентов (CREATE TABLE + INSERT … SELECT)",
        "prompt": (
            "Создайте таблицу vip_customer со столбцами customer_id (INTEGER, "
            "первичный ключ), full_name (TEXT NOT NULL) и total_paid (REAL NOT NULL). "
            "Заполните её клиентами, заплатившими в сумме больше 180: full_name — имя "
            "и фамилия через пробел, total_paid — сумма платежей, округлённая до 2 "
            "знаков. Проверка покажет содержимое таблицы."
        ),
        "hint": (
            "Сначала CREATE TABLE, затем INSERT INTO vip_customer (…) SELECT … FROM "
            "customer JOIN payment … GROUP BY … HAVING SUM(p.amount) > 180. "
            "Команды разделяются точкой с запятой."
        ),
        "starter": SANDBOX_STARTER,
        "solution": (
            "CREATE TABLE vip_customer (\n"
            "    customer_id INTEGER PRIMARY KEY,\n"
            "    full_name   TEXT NOT NULL,\n"
            "    total_paid  REAL NOT NULL\n"
            ");\n\n"
            "INSERT INTO vip_customer (customer_id, full_name, total_paid)\n"
            "SELECT c.customer_id,\n"
            "       c.first_name || ' ' || c.last_name,\n"
            "       ROUND(SUM(p.amount), 2)\n"
            "FROM customer AS c\n"
            "JOIN payment AS p ON p.customer_id = c.customer_id\n"
            "GROUP BY c.customer_id\n"
            "HAVING SUM(p.amount) > 180;"
        ),
        "check": (
            "SELECT customer_id, full_name, total_paid FROM vip_customer "
            "ORDER BY customer_id"
        ),
        "position": 4,
        "expected_columns": ["customer_id", "full_name", "total_paid"],
        "tables": ["customer", "payment"],
        "expected_rows": 6,
    },
]
