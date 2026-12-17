"""Задания на собственной учебной базе «Кинотеатр» (data/cinema.db).

База спроектирована в 3НФ и заполнена вымышленными данными скриптом
scripts/build_cinema.py: кинотеатры, залы и места, фильмы и жанры,
сеансы, билеты, зрители с уровнями лояльности, сотрудники и отзывы."""

CINEMA_TOPICS = [
    ('cinema-basics', 'Основы SELECT', 'Фильтрация фильмов и зрителей: AND, BETWEEN, IS NULL и сортировка.', 2001),
    ('cinema-joins', 'Соединения и агрегация', 'Кинотеатр → зал → сеанс → билет: цепочки JOIN, GROUP BY, HAVING и LEFT JOIN.', 2002),
    ('cinema-advanced', 'Подзапросы и CTE', 'Сравнение со средним, лучший фильм каждого кинотеатра, CTE по шагам.', 2003),
    ('cinema-text-dates', 'Текст, даты и NULL', 'Дни недели, время окончания сеанса, годы рождения и склейка строк.', 2004),
    ('cinema-sales', 'Аналитика кинотеатров', 'Выручка по месяцам, заполняемость залов и доля возвратов.', 2005),
    ('cinema-set-subqueries', 'Объединения и подзапросы', 'UNION ALL, NOT EXISTS и подзапрос в FROM.', 2006),
    ('cinema-functions', 'Функции и пагинация', 'Агрегаты по типам мест, разбор e-mail и LIMIT с OFFSET.', 2007),
    ('cinema-modify', 'Изменение данных (песочница)', 'INSERT … SELECT, UPDATE по подзапросу и DELETE пустых сеансов на копии базы.', 2008),
    ('cinema-conditions', 'Условия и пропуски', 'CASE для возрастных групп, COALESCE, сводная таблица и EXCEPT.', 2009),
    ('cinema-windows', 'Оконные функции', 'Топ-3 фильмов в каждом кинотеатре, нарастающий итог, PARTITION BY и LAG.', 2010),
    ('cinema-recursion', 'Рекурсия и иерархии', 'Подчинённые директора, путь до управляющего сетью и календарь сеансов.', 2011),
    ('cinema-design', 'Проектирование и транзакции (песочница)', 'CREATE TABLE с CHECK и FK, представление, транзакция продажи билетов и UPSERT отзыва.', 2012),
]

CINEMA_TASKS = [
    {
        'topic': 'cinema-basics',
        'slug': 'cinema-adult-films',
        'title': 'Фильмы 18+',
        'prompt': (
            "Выведите фильмы с возрастным рейтингом '18+'. Столбцы: film_id, title, "
            'duration_min. Сортировка: title.'
        ),
        'hint': 'Рейтинг хранится текстом в столбце age_rating.',
        'starter': '',
        'solution': (
            'SELECT film_id, title, duration_min\n'
            'FROM films\n'
            "WHERE age_rating = '18+'\n"
            'ORDER BY title;'
        ),
        'position': 1,
        'expected_columns': ['film_id', 'title', 'duration_min'],
        'tables': ['films'],
        'expected_rows': 3,
    },
    {
        'topic': 'cinema-basics',
        'slug': 'cinema-long-films',
        'title': 'Фильмы длиннее двух часов',
        'prompt': (
            'Найдите фильмы длительностью больше 120 минут. Столбцы: title, director, '
            'duration_min. Сортировка: duration_min по убыванию, затем title.'
        ),
        'hint': 'WHERE duration_min > 120 и сортировка по двум столбцам.',
        'starter': '',
        'solution': (
            'SELECT title, director, duration_min\n'
            'FROM films\n'
            'WHERE duration_min > 120\n'
            'ORDER BY duration_min DESC, title;'
        ),
        'position': 2,
        'expected_columns': ['title', 'director', 'duration_min'],
        'tables': ['films'],
        'expected_rows': 4,
    },
    {
        'topic': 'cinema-basics',
        'slug': 'cinema-no-contacts',
        'title': 'Зрители без контактов',
        'prompt': (
            'Найдите зрителей из Казани, у которых не указаны ни телефон, ни e-mail. '
            'Столбцы: customer_id, first_name, last_name. Сортировка: last_name, '
            'first_name, customer_id.'
        ),
        'hint': (
            'Пустое значение проверяется через IS NULL, а не = NULL: phone IS NULL AND '
            'email IS NULL.'
        ),
        'starter': '',
        'solution': (
            'SELECT customer_id, first_name, last_name\n'
            'FROM customers\n'
            "WHERE city = 'Казань' AND phone IS NULL AND email IS NULL\n"
            'ORDER BY last_name, first_name, customer_id;'
        ),
        'position': 3,
        'expected_columns': ['customer_id', 'first_name', 'last_name'],
        'tables': ['customers'],
        'expected_rows': 15,
    },
    {
        'topic': 'cinema-basics',
        'slug': 'cinema-november-premieres',
        'title': 'Премьеры ноября',
        'prompt': (
            'Выведите фильмы, премьера которых прошла с 1 по 30 ноября 2026 года. '
            'Столбцы: title, premiere_date, age_rating. Сортировка: premiere_date, затем '
            'title.'
        ),
        'hint': (
            "Даты хранятся строками 'ГГГГ-ММ-ДД', поэтому работает BETWEEN '2026-11-01' "
            "AND '2026-11-30'."
        ),
        'starter': '',
        'solution': (
            'SELECT title, premiere_date, age_rating\n'
            'FROM films\n'
            "WHERE premiere_date BETWEEN '2026-11-01' AND '2026-11-30'\n"
            'ORDER BY premiere_date, title;'
        ),
        'position': 4,
        'expected_columns': ['title', 'premiere_date', 'age_rating'],
        'tables': ['films'],
        'expected_rows': 8,
    },
    {
        'topic': 'cinema-joins',
        'slug': 'cinema-hall-capacity',
        'title': 'Залы и места кинотеатров',
        'prompt': (
            'Для каждого кинотеатра посчитайте число залов и общее число мест (seat_rows '
            '* seats_per_row). Столбцы: cinema, halls, seats. Сортировка: seats по '
            'убыванию.'
        ),
        'hint': (
            'JOIN halls ON halls.cinema_id = cinemas.cinema_id, затем COUNT(*) и '
            'SUM(h.seat_rows * h.seats_per_row) с группировкой по кинотеатру.'
        ),
        'starter': '',
        'solution': (
            'SELECT c.name AS cinema, COUNT(*) AS halls, SUM(h.seat_rows * '
            'h.seats_per_row) AS seats\n'
            'FROM cinemas AS c\n'
            'JOIN halls AS h ON h.cinema_id = c.cinema_id\n'
            'GROUP BY c.cinema_id, c.name\n'
            'ORDER BY seats DESC;'
        ),
        'position': 1,
        'expected_columns': ['cinema', 'halls', 'seats'],
        'tables': ['cinemas', 'halls'],
        'expected_rows': 3,
    },
    {
        'topic': 'cinema-joins',
        'slug': 'cinema-chess-schedule',
        'title': 'Расписание «Шахматиста»',
        'prompt': (
            'Выведите все сеансы фильма «Шахматист» 1 ноября 2026 года во всех '
            'кинотеатрах. Столбцы: starts_at, cinema, hall, base_price. Сортировка: '
            'starts_at, cinema, hall.'
        ),
        'hint': (
            'Цепочка: screenings → films (название), screenings → halls → cinemas. День '
            'сеанса даёт date(s.starts_at).'
        ),
        'starter': '',
        'solution': (
            'SELECT s.starts_at, c.name AS cinema, h.name AS hall, s.base_price\n'
            'FROM screenings AS s\n'
            'JOIN films AS f ON f.film_id = s.film_id\n'
            'JOIN halls AS h ON h.hall_id = s.hall_id\n'
            'JOIN cinemas AS c ON c.cinema_id = h.cinema_id\n'
            "WHERE f.title = 'Шахматист' AND date(s.starts_at) = '2026-11-01'\n"
            'ORDER BY s.starts_at, cinema, hall;'
        ),
        'position': 2,
        'expected_columns': ['starts_at', 'cinema', 'hall', 'base_price'],
        'tables': ['screenings', 'films', 'halls', 'cinemas'],
        'expected_rows': 7,
    },
    {
        'topic': 'cinema-joins',
        'slug': 'cinema-cashier-sales',
        'title': 'Лучшие кассиры',
        'prompt': (
            "Посчитайте оплаченные билеты (status = 'paid'), проданные каждым "
            'сотрудником на кассе, и оставьте тех, кто продал больше 1500. Столбцы: '
            'employee_id, full_name (имя и фамилия через пробел), cinema, tickets. '
            'Сортировка: tickets по убыванию, затем employee_id.'
        ),
        'hint': (
            'Продавец билета — tickets.sold_by. Условие на результат группировки пишется '
            'в HAVING COUNT(…) > 1500.'
        ),
        'starter': '',
        'solution': (
            "SELECT e.employee_id, e.first_name || ' ' || e.last_name AS full_name,\n"
            '       c.name AS cinema, COUNT(t.ticket_id) AS tickets\n'
            'FROM employees AS e\n'
            'JOIN cinemas AS c ON c.cinema_id = e.cinema_id\n'
            'JOIN tickets AS t ON t.sold_by = e.employee_id\n'
            "WHERE t.status = 'paid'\n"
            'GROUP BY e.employee_id, full_name, cinema\n'
            'HAVING COUNT(t.ticket_id) > 1500\n'
            'ORDER BY tickets DESC, e.employee_id;'
        ),
        'position': 3,
        'expected_columns': ['employee_id', 'full_name', 'cinema', 'tickets'],
        'tables': ['employees', 'cinemas', 'tickets'],
        'expected_rows': 6,
    },
    {
        'topic': 'cinema-joins',
        'slug': 'cinema-films-never-shown',
        'title': 'Фильмы без сеансов',
        'prompt': (
            'Найдите фильмы, на которые не было ни одного сеанса. Столбцы: film_id, '
            'title, premiere_date. Сортировка: premiere_date, затем film_id.'
        ),
        'hint': 'LEFT JOIN screenings и WHERE s.screening_id IS NULL.',
        'starter': '',
        'solution': (
            'SELECT f.film_id, f.title, f.premiere_date\n'
            'FROM films AS f\n'
            'LEFT JOIN screenings AS s ON s.film_id = f.film_id\n'
            'WHERE s.screening_id IS NULL\n'
            'ORDER BY f.premiere_date, f.film_id;'
        ),
        'position': 4,
        'expected_columns': ['film_id', 'title', 'premiere_date'],
        'tables': ['films', 'screenings'],
        'expected_rows': 2,
    },
    {
        'topic': 'cinema-advanced',
        'slug': 'cinema-films-above-avg-rating',
        'title': 'Фильмы выше средней оценки',
        'prompt': (
            'Найдите фильмы, средняя оценка которых в отзывах выше средней оценки по '
            'всем отзывам. Столбцы: title, avg_rating (округлить до 2 знаков). '
            'Сортировка: avg_rating по убыванию, затем title.'
        ),
        'hint': (
            'Средние по фильмам удобно собрать в CTE, а общее среднее взять скалярным '
            'подзапросом (SELECT AVG(rating) FROM reviews).'
        ),
        'starter': '',
        'solution': (
            'WITH r AS (\n'
            '    SELECT film_id, AVG(rating) AS avg_rating\n'
            '    FROM reviews\n'
            '    GROUP BY film_id\n'
            ')\n'
            'SELECT f.title, ROUND(r.avg_rating, 2) AS avg_rating\n'
            'FROM films AS f\n'
            'JOIN r ON r.film_id = f.film_id\n'
            'WHERE r.avg_rating > (SELECT AVG(rating) FROM reviews)\n'
            'ORDER BY avg_rating DESC, f.title;'
        ),
        'position': 1,
        'expected_columns': ['title', 'avg_rating'],
        'tables': ['films', 'reviews'],
        'expected_rows': 10,
    },
    {
        'topic': 'cinema-advanced',
        'slug': 'cinema-top-film-per-cinema',
        'title': 'Хит каждого кинотеатра',
        'prompt': (
            'Для каждого кинотеатра найдите фильм с наибольшим числом оплаченных '
            'билетов. Столбцы: cinema, title, tickets. Сортировка: cinema.'
        ),
        'hint': (
            'Посчитайте билеты по паре (кинотеатр, фильм), затем ROW_NUMBER() OVER '
            '(PARTITION BY cinema_id ORDER BY tickets DESC, film_id) и оставьте номер 1.'
        ),
        'starter': '',
        'solution': (
            'WITH sales AS (\n'
            '    SELECT h.cinema_id, s.film_id, COUNT(*) AS tickets\n'
            '    FROM tickets AS t\n'
            '    JOIN screenings AS s ON s.screening_id = t.screening_id\n'
            '    JOIN halls AS h ON h.hall_id = s.hall_id\n'
            "    WHERE t.status = 'paid'\n"
            '    GROUP BY h.cinema_id, s.film_id\n'
            '), ranked AS (\n'
            '    SELECT cinema_id, film_id, tickets,\n'
            '           ROW_NUMBER() OVER (PARTITION BY cinema_id ORDER BY tickets DESC, '
            'film_id) AS rn\n'
            '    FROM sales\n'
            ')\n'
            'SELECT c.name AS cinema, f.title, r.tickets\n'
            'FROM ranked AS r\n'
            'JOIN cinemas AS c ON c.cinema_id = r.cinema_id\n'
            'JOIN films AS f ON f.film_id = r.film_id\n'
            'WHERE r.rn = 1\n'
            'ORDER BY cinema;'
        ),
        'position': 2,
        'expected_columns': ['cinema', 'title', 'tickets'],
        'tables': ['tickets', 'screenings', 'halls', 'cinemas', 'films'],
        'expected_rows': 3,
    },
    {
        'topic': 'cinema-advanced',
        'slug': 'cinema-big-spenders',
        'title': 'Самые щедрые зрители',
        'prompt': (
            'Найдите зрителей, которые потратили на оплаченные билеты больше 60 000 ₽. '
            'Столбцы: customer_id, first_name, last_name, total. Сортировка: total по '
            'убыванию, затем customer_id.'
        ),
        'hint': (
            'Суммы по зрителям посчитайте в CTE (билеты без customer_id не учитывайте), '
            'затем соедините с customers и отфильтруйте.'
        ),
        'starter': '',
        'solution': (
            'WITH spent AS (\n'
            '    SELECT customer_id, SUM(price) AS total\n'
            '    FROM tickets\n'
            "    WHERE status = 'paid' AND customer_id IS NOT NULL\n"
            '    GROUP BY customer_id\n'
            ')\n'
            'SELECT c.customer_id, c.first_name, c.last_name, s.total\n'
            'FROM spent AS s\n'
            'JOIN customers AS c ON c.customer_id = s.customer_id\n'
            'WHERE s.total > 60000\n'
            'ORDER BY s.total DESC, c.customer_id;'
        ),
        'position': 3,
        'expected_columns': ['customer_id', 'first_name', 'last_name', 'total'],
        'tables': ['tickets', 'customers'],
        'expected_rows': 7,
    },
    {
        'topic': 'cinema-text-dates',
        'slug': 'cinema-weekday-screenings',
        'title': 'Сеансы по дням недели',
        'prompt': (
            "Посчитайте сеансы по дням недели. Номер дня даёт strftime('%w', starts_at): "
            '0 — воскресенье, 6 — суббота. Столбцы: weekday (число), screenings. '
            'Сортировка: weekday.'
        ),
        'hint': 'strftime возвращает текст; CAST(… AS INTEGER) превратит его в число.',
        'starter': '',
        'solution': (
            "SELECT CAST(strftime('%w', starts_at) AS INTEGER) AS weekday, COUNT(*) AS "
            'screenings\n'
            'FROM screenings\n'
            'GROUP BY weekday\n'
            'ORDER BY weekday;'
        ),
        'position': 1,
        'expected_columns': ['weekday', 'screenings'],
        'tables': ['screenings'],
        'expected_rows': 7,
    },
    {
        'topic': 'cinema-text-dates',
        'slug': 'cinema-imax-end-times',
        'title': 'Когда закончится сеанс',
        'prompt': (
            'Для сеансов в зале IMAX 7 ноября 2026 года выведите время начала, фильм и '
            'время окончания (начало + длительность фильма). Столбцы: starts (ЧЧ:ММ), '
            'title, ends (ЧЧ:ММ). Сортировка: starts_at.'
        ),
        'hint': (
            "datetime(s.starts_at, '+' || f.duration_min || ' minutes') прибавляет "
            "минуты, а strftime('%H:%M', …) оставляет только часы и минуты."
        ),
        'starter': '',
        'solution': (
            "SELECT strftime('%H:%M', s.starts_at) AS starts, f.title,\n"
            "       strftime('%H:%M', datetime(s.starts_at, '+' || f.duration_min || ' "
            "minutes')) AS ends\n"
            'FROM screenings AS s\n'
            'JOIN films AS f ON f.film_id = s.film_id\n'
            'JOIN halls AS h ON h.hall_id = s.hall_id\n'
            "WHERE h.name = 'IMAX' AND date(s.starts_at) = '2026-11-07'\n"
            'ORDER BY s.starts_at;'
        ),
        'position': 2,
        'expected_columns': ['starts', 'title', 'ends'],
        'tables': ['screenings', 'films', 'halls'],
        'expected_rows': 5,
    },
    {
        'topic': 'cinema-text-dates',
        'slug': 'cinema-born-2000',
        'title': 'Зрители 2000 года рождения',
        'prompt': (
            'Найдите зрителей, родившихся в 2000 году. Столбцы: customer_id, full_name '
            '(имя и фамилия через пробел), birth_date. Сортировка: birth_date, затем '
            'customer_id.'
        ),
        'hint': "Год из даты — strftime('%Y', birth_date); склейка строк — оператор ||.",
        'starter': '',
        'solution': (
            "SELECT customer_id, first_name || ' ' || last_name AS full_name, birth_date\n"
            'FROM customers\n'
            "WHERE strftime('%Y', birth_date) = '2000'\n"
            'ORDER BY birth_date, customer_id;'
        ),
        'position': 3,
        'expected_columns': ['customer_id', 'full_name', 'birth_date'],
        'tables': ['customers'],
        'expected_rows': 21,
    },
    {
        'topic': 'cinema-sales',
        'slug': 'cinema-monthly-revenue',
        'title': 'Выручка кинотеатров по месяцам',
        'prompt': (
            'Посчитайте выручку от оплаченных билетов по кинотеатрам и месяцам сеанса. '
            "Столбцы: cinema, month ('ГГГГ-ММ'), revenue. Сортировка: cinema, month."
        ),
        'hint': (
            "Месяц — strftime('%Y-%m', s.starts_at). Группируйте сразу по двум столбцам."
        ),
        'starter': '',
        'solution': (
            "SELECT c.name AS cinema, strftime('%Y-%m', s.starts_at) AS month, "
            'SUM(t.price) AS revenue\n'
            'FROM tickets AS t\n'
            'JOIN screenings AS s ON s.screening_id = t.screening_id\n'
            'JOIN halls AS h ON h.hall_id = s.hall_id\n'
            'JOIN cinemas AS c ON c.cinema_id = h.cinema_id\n'
            "WHERE t.status = 'paid'\n"
            'GROUP BY c.name, month\n'
            'ORDER BY cinema, month;'
        ),
        'position': 1,
        'expected_columns': ['cinema', 'month', 'revenue'],
        'tables': ['tickets', 'screenings', 'halls', 'cinemas'],
        'expected_rows': 6,
    },
    {
        'topic': 'cinema-sales',
        'slug': 'cinema-hall-occupancy',
        'title': 'Заполняемость залов',
        'prompt': (
            'Посчитайте для каждого зала число сеансов, оплаченных билетов и среднюю '
            'заполняемость в процентах: билеты / (сеансы × число мест в зале) × 100. '
            'Столбцы: cinema, hall, screenings, tickets, occupancy_pct (1 знак). '
            'Сортировка: occupancy_pct по убыванию, затем cinema, hall.'
        ),
        'hint': (
            'Число мест зала — COUNT(*) из seats. Сеансы без билетов тоже должны '
            "учитываться: LEFT JOIN tickets с условием t.status = 'paid' прямо в ON и "
            'COUNT(DISTINCT s.screening_id).'
        ),
        'starter': '',
        'solution': (
            'WITH cap AS (\n'
            '    SELECT hall_id, COUNT(*) AS seats FROM seats GROUP BY hall_id\n'
            '), sold AS (\n'
            '    SELECT s.hall_id, COUNT(DISTINCT s.screening_id) AS screenings, '
            'COUNT(t.ticket_id) AS tickets\n'
            '    FROM screenings AS s\n'
            '    LEFT JOIN tickets AS t ON t.screening_id = s.screening_id AND t.status '
            "= 'paid'\n"
            '    GROUP BY s.hall_id\n'
            ')\n'
            'SELECT c.name AS cinema, h.name AS hall, so.screenings, so.tickets,\n'
            '       ROUND(100.0 * so.tickets / (so.screenings * cap.seats), 1) AS '
            'occupancy_pct\n'
            'FROM halls AS h\n'
            'JOIN cinemas AS c ON c.cinema_id = h.cinema_id\n'
            'JOIN cap ON cap.hall_id = h.hall_id\n'
            'JOIN sold AS so ON so.hall_id = h.hall_id\n'
            'ORDER BY occupancy_pct DESC, cinema, hall;'
        ),
        'position': 2,
        'expected_columns': ['cinema', 'hall', 'screenings', 'tickets', 'occupancy_pct'],
        'tables': ['halls', 'cinemas', 'seats', 'screenings', 'tickets'],
        'expected_rows': 9,
    },
    {
        'topic': 'cinema-sales',
        'slug': 'cinema-refund-rate',
        'title': 'Доля возвратов по фильмам',
        'prompt': (
            'Для фильмов, на которые продано не меньше 3000 билетов (вместе с '
            "возвратами), посчитайте число возвратов (status = 'refunded') и их долю в "
            'процентах. Столбцы: title, tickets, refunded, refund_pct (2 знака). '
            'Сортировка: refund_pct по убыванию, затем title.'
        ),
        'hint': (
            "Возвраты считает SUM(CASE WHEN t.status = 'refunded' THEN 1 ELSE 0 END). "
            'Фильтр по числу билетов — в HAVING.'
        ),
        'starter': '',
        'solution': (
            'SELECT f.title, COUNT(*) AS tickets,\n'
            "       SUM(CASE WHEN t.status = 'refunded' THEN 1 ELSE 0 END) AS refunded,\n"
            "       ROUND(100.0 * SUM(CASE WHEN t.status = 'refunded' THEN 1 ELSE 0 END) "
            '/ COUNT(*), 2) AS refund_pct\n'
            'FROM tickets AS t\n'
            'JOIN screenings AS s ON s.screening_id = t.screening_id\n'
            'JOIN films AS f ON f.film_id = s.film_id\n'
            'GROUP BY f.film_id, f.title\n'
            'HAVING COUNT(*) >= 3000\n'
            'ORDER BY refund_pct DESC, f.title;'
        ),
        'position': 3,
        'expected_columns': ['title', 'tickets', 'refunded', 'refund_pct'],
        'tables': ['tickets', 'screenings', 'films'],
        'expected_rows': 7,
    },
    {
        'topic': 'cinema-set-subqueries',
        'slug': 'cinema-vip-directory',
        'title': 'Справочник VIP-персон',
        'prompt': (
            'Соберите в один список зрителей уровня лояльности 4 (Платина) и '
            'руководителей: управляющего сетью (manager_id IS NULL) и директоров '
            "кинотеатров (position = 'Директор кинотеатра'). Используйте UNION ALL. "
            "Столбцы: role ('зритель' или 'сотрудник'), full_name. Сортировка: role, "
            'full_name.'
        ),
        'hint': (
            'В обоих запросах должно быть одинаковое число столбцов. Текстовая константа '
            "задаёт роль: SELECT 'зритель' AS role, first_name || ' ' || last_name …"
        ),
        'starter': '',
        'solution': (
            "SELECT 'зритель' AS role, first_name || ' ' || last_name AS full_name\n"
            'FROM customers\n'
            'WHERE level_id = 4\n'
            'UNION ALL\n'
            "SELECT 'сотрудник', first_name || ' ' || last_name\n"
            'FROM employees\n'
            "WHERE manager_id IS NULL OR position = 'Директор кинотеатра'\n"
            'ORDER BY role, full_name;'
        ),
        'position': 1,
        'expected_columns': ['role', 'full_name'],
        'tables': ['customers', 'employees'],
        'expected_rows': 10,
    },
    {
        'topic': 'cinema-set-subqueries',
        'slug': 'cinema-never-bought',
        'title': 'Зарегистрировались, но не купили',
        'prompt': (
            'Найдите зрителей из Санкт-Петербурга, которые ни разу не покупали билет. '
            'Используйте NOT EXISTS. Столбцы: customer_id, first_name, last_name, '
            'registered_on. Сортировка: registered_on, затем customer_id.'
        ),
        'hint': (
            'NOT EXISTS (SELECT 1 FROM tickets AS t WHERE t.customer_id = c.customer_id) '
            '— подзапрос связан с внешней строкой.'
        ),
        'starter': '',
        'solution': (
            'SELECT c.customer_id, c.first_name, c.last_name, c.registered_on\n'
            'FROM customers AS c\n'
            "WHERE c.city = 'Санкт-Петербург'\n"
            '  AND NOT EXISTS (SELECT 1 FROM tickets AS t WHERE t.customer_id = '
            'c.customer_id)\n'
            'ORDER BY c.registered_on, c.customer_id;'
        ),
        'position': 2,
        'expected_columns': ['customer_id', 'first_name', 'last_name', 'registered_on'],
        'tables': ['customers', 'tickets'],
        'expected_rows': 14,
    },
    {
        'topic': 'cinema-set-subqueries',
        'slug': 'cinema-avg-tickets-per-screening',
        'title': 'Сколько зрителей на сеансе',
        'prompt': (
            'Посчитайте среднее число оплаченных билетов на один сеанс в каждом '
            'кинотеатре, учитывая и пустые сеансы. Используйте подзапрос в FROM. '
            'Столбцы: cinema, avg_tickets (1 знак). Сортировка: avg_tickets по убыванию.'
        ),
        'hint': (
            'Во внутреннем запросе посчитайте билеты каждого сеанса (LEFT JOIN, условие '
            'status в ON), во внешнем — AVG по кинотеатрам.'
        ),
        'starter': '',
        'solution': (
            'SELECT c.name AS cinema, ROUND(AVG(x.tickets), 1) AS avg_tickets\n'
            'FROM (\n'
            '    SELECT s.screening_id, s.hall_id, COUNT(t.ticket_id) AS tickets\n'
            '    FROM screenings AS s\n'
            '    LEFT JOIN tickets AS t ON t.screening_id = s.screening_id AND t.status '
            "= 'paid'\n"
            '    GROUP BY s.screening_id, s.hall_id\n'
            ') AS x\n'
            'JOIN halls AS h ON h.hall_id = x.hall_id\n'
            'JOIN cinemas AS c ON c.cinema_id = h.cinema_id\n'
            'GROUP BY c.cinema_id, c.name\n'
            'ORDER BY avg_tickets DESC;'
        ),
        'position': 3,
        'expected_columns': ['cinema', 'avg_tickets'],
        'tables': ['screenings', 'tickets', 'halls', 'cinemas'],
        'expected_rows': 3,
    },
    {
        'topic': 'cinema-functions',
        'slug': 'cinema-seat-type-prices',
        'title': 'Цены по типам мест',
        'prompt': (
            'Для каждого типа места посчитайте оплаченные билеты, минимальную, '
            'максимальную и среднюю цену. Столбцы: seat_type, tickets, min_price, '
            'max_price, avg_price (2 знака). Сортировка: avg_price по убыванию.'
        ),
        'hint': (
            'Тип места хранится в seats.seat_type, цена — в tickets.price. Нужны COUNT, '
            'MIN, MAX, AVG и ROUND.'
        ),
        'starter': '',
        'solution': (
            'SELECT se.seat_type, COUNT(*) AS tickets, MIN(t.price) AS min_price,\n'
            '       MAX(t.price) AS max_price, ROUND(AVG(t.price), 2) AS avg_price\n'
            'FROM tickets AS t\n'
            'JOIN seats AS se ON se.seat_id = t.seat_id\n'
            "WHERE t.status = 'paid'\n"
            'GROUP BY se.seat_type\n'
            'ORDER BY avg_price DESC;'
        ),
        'position': 1,
        'expected_columns': ['seat_type', 'tickets', 'min_price', 'max_price', 'avg_price'],
        'tables': ['tickets', 'seats'],
        'expected_rows': 3,
    },
    {
        'topic': 'cinema-functions',
        'slug': 'cinema-email-domains',
        'title': 'Почтовые домены зрителей',
        'prompt': (
            'Выделите из e-mail домен (часть после @) и посчитайте зрителей с каждым '
            'доменом. Зрителей без e-mail не учитывайте. Столбцы: domain, customers. '
            'Сортировка: customers по убыванию, затем domain.'
        ),
        'hint': (
            "instr(email, '@') находит позицию @, а substr(email, позиция + 1) "
            'возвращает всё после неё.'
        ),
        'starter': '',
        'solution': (
            "SELECT substr(email, instr(email, '@') + 1) AS domain, COUNT(*) AS "
            'customers\n'
            'FROM customers\n'
            'WHERE email IS NOT NULL\n'
            'GROUP BY domain\n'
            'ORDER BY customers DESC, domain;'
        ),
        'position': 2,
        'expected_columns': ['domain', 'customers'],
        'tables': ['customers'],
        'expected_rows': 3,
    },
    {
        'topic': 'cinema-functions',
        'slug': 'cinema-tickets-page-two',
        'title': 'Вторая страница покупок',
        'prompt': (
            'Покажите вторую страницу истории покупок зрителя с customer_id = 934 по 5 '
            'билетов на странице. Столбцы: ticket_id, title, starts_at, price. '
            'Сортировка: sold_at, затем ticket_id.'
        ),
        'hint': 'Вторая страница по 5 строк — LIMIT 5 OFFSET 5.',
        'starter': '',
        'solution': (
            'SELECT t.ticket_id, f.title, s.starts_at, t.price\n'
            'FROM tickets AS t\n'
            'JOIN screenings AS s ON s.screening_id = t.screening_id\n'
            'JOIN films AS f ON f.film_id = s.film_id\n'
            'WHERE t.customer_id = 934\n'
            'ORDER BY t.sold_at, t.ticket_id\n'
            'LIMIT 5 OFFSET 5;'
        ),
        'position': 3,
        'expected_columns': ['ticket_id', 'title', 'starts_at', 'price'],
        'tables': ['tickets', 'screenings', 'films'],
        'expected_rows': 5,
    },
    {
        'topic': 'cinema-modify',
        'slug': 'cinema-insert-film',
        'kind': 'modify',
        'title': 'Новый фильм с жанрами',
        'prompt': (
            'Добавьте фильм «Зимний сад»: режиссёр Вера Котова, страна Россия, премьера '
            "2026-12-24, 105 минут, рейтинг '6+', оценки критиков пока нет. Затем "
            'привяжите к нему жанры «Семейный» и «Мелодрама» одним запросом INSERT … '
            'SELECT. Проверка покажет новый фильм и его жанры.'
        ),
        'hint': (
            'film_id не указывайте — он присвоится сам. Для жанров: INSERT INTO '
            'film_genres (film_id, genre_id) SELECT f.film_id, g.genre_id FROM films AS '
            "f, genres AS g WHERE f.title = 'Зимний сад' AND g.name IN (…)."
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы «Кинотеатр»\n'
        ),
        'solution': (
            'INSERT INTO films (title, director, country, premiere_date, duration_min, '
            'age_rating)\n'
            "VALUES ('Зимний сад', 'Вера Котова', 'Россия', '2026-12-24', 105, '6+');\n"
            '\n'
            'INSERT INTO film_genres (film_id, genre_id)\n'
            'SELECT f.film_id, g.genre_id\n'
            'FROM films AS f, genres AS g\n'
            "WHERE f.title = 'Зимний сад' AND g.name IN ('Семейный', 'Мелодрама');"
        ),
        'check': (
            'SELECT f.film_id, f.title, f.critic_score, g.name AS genre FROM films AS f '
            'JOIN film_genres AS fg ON fg.film_id = f.film_id JOIN genres AS g ON '
            'g.genre_id = fg.genre_id WHERE f.film_id > 24 ORDER BY g.name'
        ),
        'position': 1,
        'expected_columns': ['film_id', 'title', 'critic_score', 'genre'],
        'tables': ['films', 'film_genres', 'genres'],
        'expected_rows': 2,
    },
    {
        'topic': 'cinema-modify',
        'slug': 'cinema-imax-price-up',
        'kind': 'modify',
        'title': 'Подорожание IMAX',
        'prompt': (
            'Поднимите базовую цену (base_price) на 50 ₽ для всех сеансов в залах типа '
            "'imax', которые начинаются 15 ноября 2026 года или позже. Проверка покажет "
            'цены сеансов ноября по типам залов.'
        ),
        'hint': (
            'UPDATE screenings SET base_price = base_price + 50 WHERE starts_at >= '
            "'2026-11-15' AND hall_id IN (SELECT hall_id FROM halls WHERE hall_type = "
            "'imax');"
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы «Кинотеатр»\n'
        ),
        'solution': (
            'UPDATE screenings\n'
            'SET base_price = base_price + 50\n'
            "WHERE starts_at >= '2026-11-15'\n"
            "  AND hall_id IN (SELECT hall_id FROM halls WHERE hall_type = 'imax');"
        ),
        'check': (
            'SELECT h.hall_type, MIN(s.base_price) AS min_price, MAX(s.base_price) AS '
            'max_price, SUM(s.base_price) AS total FROM screenings AS s JOIN halls AS h '
            "ON h.hall_id = s.hall_id WHERE s.starts_at >= '2026-11-01' GROUP BY "
            'h.hall_type ORDER BY h.hall_type'
        ),
        'position': 2,
        'expected_columns': ['hall_type', 'min_price', 'max_price', 'total'],
        'tables': ['screenings', 'halls'],
        'expected_rows': 3,
    },
    {
        'topic': 'cinema-modify',
        'slug': 'cinema-delete-empty-screenings',
        'kind': 'modify',
        'title': 'Убрать пустые сеансы',
        'prompt': (
            'Удалите сеансы, на которые не продано ни одного билета (ни оплаченного, ни '
            'возвращённого). Сеансы с билетами трогать нельзя. Проверка покажет, сколько '
            'сеансов осталось и сколько среди них пустых.'
        ),
        'hint': (
            'DELETE FROM screenings WHERE NOT EXISTS (SELECT 1 FROM tickets AS t WHERE '
            't.screening_id = screenings.screening_id);'
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы «Кинотеатр»\n'
        ),
        'solution': (
            'DELETE FROM screenings\n'
            'WHERE NOT EXISTS (\n'
            '    SELECT 1 FROM tickets AS t WHERE t.screening_id = '
            'screenings.screening_id\n'
            ');'
        ),
        'check': (
            'SELECT COUNT(*) AS screenings, SUM(NOT EXISTS (SELECT 1 FROM tickets AS t '
            'WHERE t.screening_id = s.screening_id)) AS empty_screenings FROM screenings '
            'AS s'
        ),
        'position': 3,
        'expected_columns': ['screenings', 'empty_screenings'],
        'tables': ['screenings', 'tickets'],
        'expected_rows': 1,
    },
    {
        'topic': 'cinema-conditions',
        'slug': 'cinema-audience-groups',
        'title': 'Детские, подростковые, взрослые',
        'prompt': (
            "Разделите оплаченные билеты по возрастному рейтингу фильма: '0+' и '6+' — "
            "'детские', '12+' и '16+' — 'подростковые', '18+' — 'взрослые'. Столбцы: "
            'audience, tickets. Сортировка: tickets по убыванию.'
        ),
        'hint': (
            "CASE WHEN f.age_rating IN ('0+', '6+') THEN 'детские' WHEN … END и "
            'группировка по этому выражению.'
        ),
        'starter': '',
        'solution': (
            'SELECT CASE\n'
            "         WHEN f.age_rating IN ('0+', '6+') THEN 'детские'\n"
            "         WHEN f.age_rating IN ('12+', '16+') THEN 'подростковые'\n"
            "         ELSE 'взрослые'\n"
            '       END AS audience,\n'
            '       COUNT(*) AS tickets\n'
            'FROM tickets AS t\n'
            'JOIN screenings AS s ON s.screening_id = t.screening_id\n'
            'JOIN films AS f ON f.film_id = s.film_id\n'
            "WHERE t.status = 'paid'\n"
            'GROUP BY audience\n'
            'ORDER BY tickets DESC;'
        ),
        'position': 1,
        'expected_columns': ['audience', 'tickets'],
        'tables': ['tickets', 'screenings', 'films'],
        'expected_rows': 3,
    },
    {
        'topic': 'cinema-conditions',
        'slug': 'cinema-score-fallback',
        'title': 'Оценка критиков или зрителей',
        'prompt': (
            'Для фильмов с премьерой с 1 ноября 2026 года выведите оценку критиков, а '
            "если её нет — среднюю оценку зрителей (1 знак). Укажите источник: 'критики' "
            "или 'зрители'. Если нет ни той, ни другой, оценка останется NULL. Столбцы: "
            'title, score, source. Сортировка: premiere_date, затем title.'
        ),
        'hint': (
            'COALESCE(f.critic_score, ROUND(r.avg_rating, 1)) и CASE WHEN f.critic_score '
            "IS NULL THEN 'зрители' ELSE 'критики' END. Средние оценки соберите в CTE и "
            'присоедините через LEFT JOIN.'
        ),
        'starter': '',
        'solution': (
            'WITH r AS (\n'
            '    SELECT film_id, AVG(rating) AS avg_rating FROM reviews GROUP BY film_id\n'
            ')\n'
            'SELECT f.title,\n'
            '       COALESCE(f.critic_score, ROUND(r.avg_rating, 1)) AS score,\n'
            "       CASE WHEN f.critic_score IS NULL THEN 'зрители' ELSE 'критики' END "
            'AS source\n'
            'FROM films AS f\n'
            'LEFT JOIN r ON r.film_id = f.film_id\n'
            "WHERE f.premiere_date >= '2026-11-01'\n"
            'ORDER BY f.premiere_date, f.title;'
        ),
        'position': 2,
        'expected_columns': ['title', 'score', 'source'],
        'tables': ['films', 'reviews'],
        'expected_rows': 10,
    },
    {
        'topic': 'cinema-conditions',
        'slug': 'cinema-seat-type-pivot',
        'title': 'Сводная по типам мест',
        'prompt': (
            'Постройте сводную таблицу оплаченных билетов: строки — кинотеатры, столбцы '
            '— типы мест. Столбцы: cinema, standard, vip, sofa. Сортировка: cinema.'
        ),
        'hint': (
            "Для каждого типа — свой SUM(CASE WHEN se.seat_type = '…' THEN 1 ELSE 0 "
            'END). Кинотеатр места находится через seats → halls → cinemas.'
        ),
        'starter': '',
        'solution': (
            'SELECT c.name AS cinema,\n'
            "       SUM(CASE WHEN se.seat_type = 'standard' THEN 1 ELSE 0 END) AS "
            'standard,\n'
            "       SUM(CASE WHEN se.seat_type = 'vip' THEN 1 ELSE 0 END) AS vip,\n"
            "       SUM(CASE WHEN se.seat_type = 'sofa' THEN 1 ELSE 0 END) AS sofa\n"
            'FROM tickets AS t\n'
            'JOIN seats AS se ON se.seat_id = t.seat_id\n'
            'JOIN halls AS h ON h.hall_id = se.hall_id\n'
            'JOIN cinemas AS c ON c.cinema_id = h.cinema_id\n'
            "WHERE t.status = 'paid'\n"
            'GROUP BY c.cinema_id, c.name\n'
            'ORDER BY cinema;'
        ),
        'position': 3,
        'expected_columns': ['cinema', 'standard', 'vip', 'sofa'],
        'tables': ['tickets', 'seats', 'halls', 'cinemas'],
        'expected_rows': 3,
    },
    {
        'topic': 'cinema-conditions',
        'slug': 'cinema-cities-without-cinema',
        'title': 'Города без кинотеатра',
        'prompt': (
            'Найдите города, где живут зрители, но нет ни одного кинотеатра сети. '
            'Используйте EXCEPT. Столбец: city. Сортировка: city.'
        ),
        'hint': (
            'SELECT city FROM customers EXCEPT SELECT city FROM cinemas — EXCEPT заодно '
            'убирает повторы.'
        ),
        'starter': '',
        'solution': (
            'SELECT city FROM customers\n'
            'EXCEPT\n'
            'SELECT city FROM cinemas\n'
            'ORDER BY city;'
        ),
        'position': 4,
        'expected_columns': ['city'],
        'tables': ['customers', 'cinemas'],
        'expected_rows': 1,
    },
    {
        'topic': 'cinema-windows',
        'slug': 'cinema-top3-per-cinema',
        'title': 'Топ-3 фильмов каждого кинотеатра',
        'prompt': (
            'Для каждого кинотеатра выведите три фильма с наибольшим числом оплаченных '
            'билетов. Место считайте через DENSE_RANK внутри кинотеатра. Столбцы: '
            'cinema, place, title, tickets. Сортировка: cinema, place, title.'
        ),
        'hint': (
            'DENSE_RANK() OVER (PARTITION BY cinema_id ORDER BY tickets DESC). '
            'Фильтровать по оконной функции можно только во внешнем запросе.'
        ),
        'starter': '',
        'solution': (
            'WITH sales AS (\n'
            '    SELECT h.cinema_id, s.film_id, COUNT(*) AS tickets\n'
            '    FROM tickets AS t\n'
            '    JOIN screenings AS s ON s.screening_id = t.screening_id\n'
            '    JOIN halls AS h ON h.hall_id = s.hall_id\n'
            "    WHERE t.status = 'paid'\n"
            '    GROUP BY h.cinema_id, s.film_id\n'
            '), ranked AS (\n'
            '    SELECT cinema_id, film_id, tickets,\n'
            '           DENSE_RANK() OVER (PARTITION BY cinema_id ORDER BY tickets DESC) '
            'AS place\n'
            '    FROM sales\n'
            ')\n'
            'SELECT c.name AS cinema, r.place, f.title, r.tickets\n'
            'FROM ranked AS r\n'
            'JOIN cinemas AS c ON c.cinema_id = r.cinema_id\n'
            'JOIN films AS f ON f.film_id = r.film_id\n'
            'WHERE r.place <= 3\n'
            'ORDER BY cinema, r.place, f.title;'
        ),
        'position': 1,
        'expected_columns': ['cinema', 'place', 'title', 'tickets'],
        'tables': ['tickets', 'screenings', 'halls', 'cinemas', 'films'],
        'expected_rows': 9,
    },
    {
        'topic': 'cinema-windows',
        'slug': 'cinema-mayak-running-revenue',
        'title': 'Нарастающая выручка «Маяка»',
        'prompt': (
            'Для кинотеатра «Маяк» посчитайте выручку от оплаченных билетов по дням '
            'ноября 2026 года и нарастающий итог с начала месяца. Столбцы: day, revenue, '
            'running_total. Сортировка: day.'
        ),
        'hint': (
            'Сначала выручка по дням (date(s.starts_at)), затем SUM(revenue) OVER (ORDER '
            'BY day).'
        ),
        'starter': '',
        'solution': (
            'WITH d AS (\n'
            '    SELECT date(s.starts_at) AS day, SUM(t.price) AS revenue\n'
            '    FROM tickets AS t\n'
            '    JOIN screenings AS s ON s.screening_id = t.screening_id\n'
            '    JOIN halls AS h ON h.hall_id = s.hall_id\n'
            '    JOIN cinemas AS c ON c.cinema_id = h.cinema_id\n'
            "    WHERE c.name = 'Маяк' AND t.status = 'paid' AND s.starts_at >= "
            "'2026-11-01'\n"
            '    GROUP BY day\n'
            ')\n'
            'SELECT day, revenue, SUM(revenue) OVER (ORDER BY day) AS running_total\n'
            'FROM d\n'
            'ORDER BY day;'
        ),
        'position': 2,
        'expected_columns': ['day', 'revenue', 'running_total'],
        'tables': ['tickets', 'screenings', 'halls', 'cinemas'],
        'expected_rows': 30,
    },
    {
        'topic': 'cinema-windows',
        'slug': 'cinema-review-vs-film-average',
        'title': 'Оценка против среднего по фильму',
        'prompt': (
            'Для фильмов «Тень над озером» и «Звёздный путь домой» выведите каждый отзыв '
            'и среднюю оценку этого фильма рядом. Столбцы: title, review_id, rating, '
            'film_avg (2 знака). Сортировка: title, затем review_id.'
        ),
        'hint': (
            'AVG(r.rating) OVER (PARTITION BY r.film_id) — среднее считается отдельно '
            'для каждого фильма, а строки отзывов сохраняются.'
        ),
        'starter': '',
        'solution': (
            'SELECT f.title, r.review_id, r.rating,\n'
            '       ROUND(AVG(r.rating) OVER (PARTITION BY r.film_id), 2) AS film_avg\n'
            'FROM reviews AS r\n'
            'JOIN films AS f ON f.film_id = r.film_id\n'
            "WHERE f.title IN ('Тень над озером', 'Звёздный путь домой')\n"
            'ORDER BY f.title, r.review_id;'
        ),
        'position': 3,
        'expected_columns': ['title', 'review_id', 'rating', 'film_avg'],
        'tables': ['reviews', 'films'],
        'expected_rows': 87,
    },
    {
        'topic': 'cinema-windows',
        'slug': 'cinema-weekly-lag',
        'title': 'Выручка неделя к неделе',
        'prompt': (
            'Посчитайте выручку сети от оплаченных билетов по неделям (номер недели '
            "strftime('%W', starts_at)) и сравните с предыдущей неделей. Столбцы: week, "
            'revenue, prev_revenue, change. Сортировка: week.'
        ),
        'hint': (
            'LAG(revenue) OVER (ORDER BY week); change = revenue − предыдущее значение.'
        ),
        'starter': '',
        'solution': (
            'WITH w AS (\n'
            "    SELECT strftime('%W', s.starts_at) AS week, SUM(t.price) AS revenue\n"
            '    FROM tickets AS t\n'
            '    JOIN screenings AS s ON s.screening_id = t.screening_id\n'
            "    WHERE t.status = 'paid'\n"
            '    GROUP BY week\n'
            ')\n'
            'SELECT week, revenue,\n'
            '       LAG(revenue) OVER (ORDER BY week) AS prev_revenue,\n'
            '       revenue - LAG(revenue) OVER (ORDER BY week) AS change\n'
            'FROM w\n'
            'ORDER BY week;'
        ),
        'position': 4,
        'expected_columns': ['week', 'revenue', 'prev_revenue', 'change'],
        'tables': ['tickets', 'screenings'],
        'expected_rows': 10,
    },
    {
        'topic': 'cinema-recursion',
        'slug': 'cinema-mayak-team',
        'title': 'Команда директора «Маяка»',
        'prompt': (
            'Рекурсивным CTE найдите директора кинотеатра «Маяк» и всех его подчинённых '
            'на любом уровне. У директора глубина 0. Столбцы: employee_id, full_name, '
            'position, depth. Сортировка: depth, затем employee_id.'
        ),
        'hint': (
            "Стартовая строка — сотрудник с position = 'Директор кинотеатра' в «Маяке». "
            'Рекурсивная часть: JOIN employees AS e ON e.manager_id = t.employee_id.'
        ),
        'starter': '',
        'solution': (
            'WITH RECURSIVE team(employee_id, full_name, position, depth) AS (\n'
            "    SELECT e.employee_id, e.first_name || ' ' || e.last_name, e.position, 0\n"
            '    FROM employees AS e\n'
            '    JOIN cinemas AS c ON c.cinema_id = e.cinema_id\n'
            "    WHERE c.name = 'Маяк' AND e.position = 'Директор кинотеатра'\n"
            '    UNION ALL\n'
            "    SELECT e.employee_id, e.first_name || ' ' || e.last_name, e.position, "
            't.depth + 1\n'
            '    FROM employees AS e\n'
            '    JOIN team AS t ON e.manager_id = t.employee_id\n'
            ')\n'
            'SELECT employee_id, full_name, position, depth\n'
            'FROM team\n'
            'ORDER BY depth, employee_id;'
        ),
        'position': 1,
        'expected_columns': ['employee_id', 'full_name', 'position', 'depth'],
        'tables': ['employees', 'cinemas'],
        'expected_rows': 9,
    },
    {
        'topic': 'cinema-recursion',
        'slug': 'cinema-chain-paths',
        'title': 'Путь до управляющего сетью',
        'prompt': (
            'Для каждого сотрудника постройте цепочку фамилий от управляющего сетью '
            "(manager_id IS NULL) до него самого через ' > '. Столбцы: employee_id, "
            'path. Сортировка: employee_id.'
        ),
        'hint': (
            'Стартовая строка — last_name управляющего, рекурсивная часть дописывает '
            "p.path || ' > ' || e.last_name."
        ),
        'starter': '',
        'solution': (
            'WITH RECURSIVE p(employee_id, path) AS (\n'
            '    SELECT employee_id, last_name FROM employees WHERE manager_id IS NULL\n'
            '    UNION ALL\n'
            "    SELECT e.employee_id, p.path || ' > ' || e.last_name\n"
            '    FROM employees AS e\n'
            '    JOIN p ON e.manager_id = p.employee_id\n'
            ')\n'
            'SELECT employee_id, path\n'
            'FROM p\n'
            'ORDER BY employee_id;'
        ),
        'position': 2,
        'expected_columns': ['employee_id', 'path'],
        'tables': ['employees'],
        'expected_rows': 31,
    },
    {
        'topic': 'cinema-recursion',
        'slug': 'cinema-opening-week',
        'title': 'Неделя старта продаж',
        'prompt': (
            'Сгенерируйте даты с 2026-09-28 по 2026-10-04 и посчитайте сеансы в каждый '
            'день, включая дни без сеансов. Столбцы: day, screenings. Сортировка: day.'
        ),
        'hint': (
            'Рекурсивный CTE days и LEFT JOIN screenings ON date(s.starts_at) = d.day; '
            'COUNT по столбцу сеанса, а не COUNT(*).'
        ),
        'starter': '',
        'solution': (
            'WITH RECURSIVE days(day) AS (\n'
            "    SELECT '2026-09-28'\n"
            '    UNION ALL\n'
            "    SELECT date(day, '+1 day') FROM days WHERE day < '2026-10-04'\n"
            ')\n'
            'SELECT d.day, COUNT(s.screening_id) AS screenings\n'
            'FROM days AS d\n'
            'LEFT JOIN screenings AS s ON date(s.starts_at) = d.day\n'
            'GROUP BY d.day\n'
            'ORDER BY d.day;'
        ),
        'position': 3,
        'expected_columns': ['day', 'screenings'],
        'tables': ['screenings'],
        'expected_rows': 7,
    },
    {
        'topic': 'cinema-design',
        'slug': 'cinema-promo-codes-table',
        'kind': 'modify',
        'title': 'Таблица промокодов',
        'prompt': (
            'Создайте таблицу promo_codes. Столбцы по порядку: code TEXT — первичный '
            'ключ; discount_pct INTEGER NOT NULL с проверкой CHECK от 1 до 50; '
            'valid_until TEXT NOT NULL; cinema_id INTEGER — ссылка на '
            'cinemas(cinema_id), может быть NULL (промокод действует во всей сети). '
            'Проверка покажет описание столбцов.'
        ),
        'hint': (
            'code TEXT PRIMARY KEY, discount_pct INTEGER NOT NULL CHECK (discount_pct '
            'BETWEEN 1 AND 50), cinema_id INTEGER REFERENCES cinemas(cinema_id).'
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы «Кинотеатр»\n'
        ),
        'solution': (
            'CREATE TABLE promo_codes (\n'
            '    code          TEXT PRIMARY KEY,\n'
            '    discount_pct  INTEGER NOT NULL CHECK (discount_pct BETWEEN 1 AND 50),\n'
            '    valid_until   TEXT NOT NULL,\n'
            '    cinema_id     INTEGER REFERENCES cinemas(cinema_id)\n'
            ');'
        ),
        'check': (
            'SELECT p.name AS column_name, upper(p.type) AS column_type, p."notnull" AS '
            'not_null, p.pk AS pk_position, upper(p.dflt_value) AS default_value, '
            '(SELECT f."table" FROM pragma_foreign_key_list(\'promo_codes\') AS f WHERE '
            'f."from" = p.name) AS references_table, (SELECT sql LIKE \'%CHECK%\' FROM '
            "sqlite_master WHERE name = 'promo_codes') AS has_check FROM "
            "pragma_table_info('promo_codes') AS p ORDER BY p.cid"
        ),
        'position': 1,
        'expected_columns': ['column_name', 'column_type', 'not_null', 'pk_position', 'default_value', 'references_table', 'has_check'],
        'tables': ['cinemas'],
        'expected_rows': 4,
    },
    {
        'topic': 'cinema-design',
        'slug': 'cinema-film-stats-view',
        'kind': 'modify',
        'title': 'Представление статистики фильмов',
        'prompt': (
            'Создайте представление film_stats: для каждого фильма (включая фильмы без '
            'сеансов) число оплаченных билетов и выручка (0, если билетов нет). Столбцы: '
            'film_id, title, tickets, revenue. Проверка покажет тип объекта, пять самых '
            'кассовых фильмов и фильмы без сеансов.'
        ),
        'hint': (
            "films LEFT JOIN screenings LEFT JOIN tickets с условием t.status = 'paid' в "
            'ON; COUNT(t.ticket_id) и COALESCE(SUM(t.price), 0).'
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы «Кинотеатр»\n'
        ),
        'solution': (
            'CREATE VIEW film_stats AS\n'
            'SELECT f.film_id, f.title, COUNT(t.ticket_id) AS tickets,\n'
            '       COALESCE(SUM(t.price), 0) AS revenue\n'
            'FROM films AS f\n'
            'LEFT JOIN screenings AS s ON s.film_id = f.film_id\n'
            'LEFT JOIN tickets AS t ON t.screening_id = s.screening_id AND t.status = '
            "'paid'\n"
            'GROUP BY f.film_id, f.title;'
        ),
        'check': (
            'SELECT * FROM (SELECT (SELECT type FROM sqlite_master WHERE name = '
            "'film_stats') AS object_type, film_id, title, tickets, revenue FROM "
            'film_stats ORDER BY revenue DESC, film_id LIMIT 5) UNION ALL SELECT * FROM '
            "(SELECT (SELECT type FROM sqlite_master WHERE name = 'film_stats'), "
            'film_id, title, tickets, revenue FROM film_stats WHERE tickets = 0 ORDER BY '
            'film_id)'
        ),
        'position': 2,
        'expected_columns': ['object_type', 'film_id', 'title', 'tickets', 'revenue'],
        'tables': ['films', 'screenings', 'tickets'],
        'expected_rows': 7,
    },
    {
        'topic': 'cinema-design',
        'slug': 'cinema-sell-two-tickets',
        'kind': 'modify',
        'title': 'Продажа двух билетов в транзакции',
        'prompt': (
            'Зритель с customer_id = 15 покупает онлайн два места рядом на сеанс 2314 '
            "(VIP-зал): seat_id 687 и 688, по 1400 ₽ каждое, время продажи '2026-11-30 "
            "20:00:00', статус 'paid', продавца нет (sold_by — NULL). Оформите обе "
            'продажи в одной транзакции BEGIN … COMMIT: если одно место уже занято '
            '(ограничение UNIQUE (screening_id, seat_id)), не должно продаться ни одно. '
            'Проверка покажет билеты этого зрителя на сеанс.'
        ),
        'hint': (
            'BEGIN; INSERT INTO tickets (screening_id, seat_id, customer_id, sold_by, '
            'price, sold_at, status) VALUES (…), (…); COMMIT; — ticket_id не указывайте.'
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы «Кинотеатр»\n'
        ),
        'solution': (
            'BEGIN;\n'
            'INSERT INTO tickets (screening_id, seat_id, customer_id, sold_by, price, '
            'sold_at, status)\n'
            "VALUES (2314, 687, 15, NULL, 1400, '2026-11-30 20:00:00', 'paid'),\n"
            "       (2314, 688, 15, NULL, 1400, '2026-11-30 20:00:00', 'paid');\n"
            'COMMIT;'
        ),
        'check': (
            'SELECT screening_id, seat_id, customer_id, sold_by, price, sold_at, status '
            'FROM tickets WHERE screening_id = 2314 AND customer_id = 15 ORDER BY seat_id'
        ),
        'position': 3,
        'expected_columns': ['screening_id', 'seat_id', 'customer_id', 'sold_by', 'price', 'sold_at', 'status'],
        'tables': ['tickets', 'screenings', 'seats'],
        'expected_rows': 2,
    },
    {
        'topic': 'cinema-design',
        'slug': 'cinema-upsert-review',
        'kind': 'modify',
        'title': 'Обновить или добавить отзыв (UPSERT)',
        'prompt': (
            'Зритель может оставить к фильму только один отзыв (UNIQUE (film_id, '
            'customer_id)). Сохраните два отзыва к фильму с film_id = 7 одной командой '
            'INSERT … ON CONFLICT: зритель 2 (отзыв уже есть) — оценка 10, комментарий '
            "'Пересмотрел — стало ещё лучше'; зритель 1 (отзыва нет) — оценка 9, "
            "комментарий 'Сильный финал'. Время обоих — '2026-12-01 12:00:00'. При "
            'конфликте обновите rating, comment и created_at. Проверка покажет отзывы '
            'этих зрителей и общее число отзывов к фильму.'
        ),
        'hint': (
            'INSERT INTO reviews (film_id, customer_id, rating, created_at, comment) '
            'VALUES (…), (…) ON CONFLICT (film_id, customer_id) DO UPDATE SET rating = '
            'excluded.rating, … — excluded обозначает строку, которую пытались вставить.'
        ),
        'starter': (
            '-- Изменения выполняются на временной копии базы «Кинотеатр»\n'
        ),
        'solution': (
            'INSERT INTO reviews (film_id, customer_id, rating, created_at, comment)\n'
            "VALUES (7, 2, 10, '2026-12-01 12:00:00', 'Пересмотрел — стало ещё лучше'),\n"
            "       (7, 1, 9, '2026-12-01 12:00:00', 'Сильный финал')\n"
            'ON CONFLICT (film_id, customer_id) DO UPDATE SET\n'
            '    rating = excluded.rating,\n'
            '    comment = excluded.comment,\n'
            '    created_at = excluded.created_at;'
        ),
        'check': (
            'SELECT customer_id, rating, comment, created_at, (SELECT COUNT(*) FROM '
            'reviews WHERE film_id = 7) AS film_reviews FROM reviews WHERE film_id = 7 '
            'AND customer_id IN (1, 2) ORDER BY customer_id'
        ),
        'position': 4,
        'expected_columns': ['customer_id', 'rating', 'comment', 'created_at', 'film_reviews'],
        'tables': ['reviews'],
        'expected_rows': 2,
    },
]
