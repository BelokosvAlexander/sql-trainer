"""Собирает data/cinema.db — собственную учебную базу «Кинотеатр».

Использование:
    python scripts/build_cinema.py data/cinema.db

Все данные вымышлены и генерируются детерминированно (фиксированный seed),
поэтому повторный запуск даёт тот же файл. После изменения скрипта обновите
контрольную сумму в app/datasets.py.

Схема в третьей нормальной форме: сеть кинотеатров, залы и места, фильмы и
жанры, сеансы, зрители с уровнями лояльности, сотрудники с иерархией
подчинения, билеты и отзывы.
"""

import random
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path


SCHEMA = """
CREATE TABLE cinemas (
    cinema_id   INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    city        TEXT NOT NULL,
    address     TEXT NOT NULL,
    opened_on   TEXT NOT NULL
);

CREATE TABLE halls (
    hall_id        INTEGER PRIMARY KEY,
    cinema_id      INTEGER NOT NULL REFERENCES cinemas(cinema_id),
    name           TEXT NOT NULL,
    hall_type      TEXT NOT NULL CHECK (hall_type IN ('standard', 'imax', 'vip')),
    seat_rows      INTEGER NOT NULL CHECK (seat_rows > 0),
    seats_per_row  INTEGER NOT NULL CHECK (seats_per_row > 0),
    UNIQUE (cinema_id, name)
);

CREATE TABLE seats (
    seat_id    INTEGER PRIMARY KEY,
    hall_id    INTEGER NOT NULL REFERENCES halls(hall_id),
    row_no     INTEGER NOT NULL CHECK (row_no > 0),
    seat_no    INTEGER NOT NULL CHECK (seat_no > 0),
    seat_type  TEXT NOT NULL CHECK (seat_type IN ('standard', 'vip', 'sofa')),
    UNIQUE (hall_id, row_no, seat_no)
);

CREATE TABLE genres (
    genre_id  INTEGER PRIMARY KEY,
    name      TEXT NOT NULL UNIQUE
);

CREATE TABLE films (
    film_id        INTEGER PRIMARY KEY,
    title          TEXT NOT NULL,
    director       TEXT NOT NULL,
    country        TEXT NOT NULL,
    premiere_date  TEXT NOT NULL,
    duration_min   INTEGER NOT NULL CHECK (duration_min BETWEEN 40 AND 240),
    age_rating     TEXT NOT NULL CHECK (age_rating IN ('0+', '6+', '12+', '16+', '18+')),
    critic_score   REAL CHECK (critic_score BETWEEN 0 AND 10)
);

CREATE TABLE film_genres (
    film_id   INTEGER NOT NULL REFERENCES films(film_id),
    genre_id  INTEGER NOT NULL REFERENCES genres(genre_id),
    PRIMARY KEY (film_id, genre_id)
);

CREATE TABLE screenings (
    screening_id  INTEGER PRIMARY KEY,
    film_id       INTEGER NOT NULL REFERENCES films(film_id),
    hall_id       INTEGER NOT NULL REFERENCES halls(hall_id),
    starts_at     TEXT NOT NULL,
    format        TEXT NOT NULL CHECK (format IN ('2D', '3D')),
    base_price    INTEGER NOT NULL CHECK (base_price > 0),
    UNIQUE (hall_id, starts_at)
);

CREATE TABLE loyalty_levels (
    level_id      INTEGER PRIMARY KEY,
    name          TEXT NOT NULL UNIQUE,
    min_spent     INTEGER NOT NULL UNIQUE CHECK (min_spent >= 0),
    discount_pct  INTEGER NOT NULL CHECK (discount_pct BETWEEN 0 AND 50)
);

CREATE TABLE customers (
    customer_id    INTEGER PRIMARY KEY,
    first_name     TEXT NOT NULL,
    last_name      TEXT NOT NULL,
    email          TEXT UNIQUE,
    phone          TEXT,
    birth_date     TEXT,
    city           TEXT NOT NULL,
    registered_on  TEXT NOT NULL,
    level_id       INTEGER NOT NULL REFERENCES loyalty_levels(level_id)
);

CREATE TABLE employees (
    employee_id  INTEGER PRIMARY KEY,
    cinema_id    INTEGER REFERENCES cinemas(cinema_id),
    first_name   TEXT NOT NULL,
    last_name    TEXT NOT NULL,
    position     TEXT NOT NULL,
    manager_id   INTEGER REFERENCES employees(employee_id),
    hired_on     TEXT NOT NULL,
    salary       INTEGER NOT NULL CHECK (salary > 0)
);

CREATE TABLE tickets (
    ticket_id     INTEGER PRIMARY KEY,
    screening_id  INTEGER NOT NULL REFERENCES screenings(screening_id),
    seat_id       INTEGER NOT NULL REFERENCES seats(seat_id),
    customer_id   INTEGER REFERENCES customers(customer_id),
    sold_by       INTEGER REFERENCES employees(employee_id),
    price         INTEGER NOT NULL CHECK (price >= 0),
    sold_at       TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('paid', 'refunded')),
    UNIQUE (screening_id, seat_id)
);

CREATE TABLE reviews (
    review_id    INTEGER PRIMARY KEY,
    film_id      INTEGER NOT NULL REFERENCES films(film_id),
    customer_id  INTEGER NOT NULL REFERENCES customers(customer_id),
    rating       INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 10),
    created_at   TEXT NOT NULL,
    comment      TEXT,
    UNIQUE (film_id, customer_id)
);

CREATE INDEX idx_halls_cinema ON halls(cinema_id);
CREATE INDEX idx_seats_hall ON seats(hall_id);
CREATE INDEX idx_screenings_film ON screenings(film_id);
CREATE INDEX idx_screenings_starts ON screenings(starts_at);
CREATE INDEX idx_tickets_customer ON tickets(customer_id);
CREATE INDEX idx_tickets_seller ON tickets(sold_by);
CREATE INDEX idx_reviews_customer ON reviews(customer_id);
CREATE INDEX idx_employees_manager ON employees(manager_id);
CREATE INDEX idx_customers_level ON customers(level_id);
"""

CINEMAS = [
    (1, "Звезда", "Москва", "ул. Садовая, 12", "2014-09-01"),
    (2, "Маяк", "Казань", "ул. Набережная, 3", "2017-03-15"),
    (3, "Орбита", "Новосибирск", "пр. Космонавтов, 41", "2020-12-20"),
]

# (cinema_id, название, тип, рядов, мест в ряду)
HALLS = [
    (1, "Зал 1", "standard", 12, 18),
    (1, "Зал 2", "standard", 10, 14),
    (1, "IMAX", "imax", 15, 22),
    (1, "VIP", "vip", 5, 8),
    (2, "Зал 1", "standard", 11, 16),
    (2, "Зал 2", "standard", 8, 12),
    (2, "VIP", "vip", 4, 8),
    (3, "Зал 1", "standard", 12, 16),
    (3, "Зал 2", "standard", 10, 12),
]

GENRES = [
    "Драма", "Комедия", "Боевик", "Фантастика", "Мультфильм", "Ужасы",
    "Триллер", "Мелодрама", "Приключения", "Документальный", "Детектив", "Семейный",
]

# название, режиссёр, страна, премьера, минут, возраст, оценка критиков, жанры
FILMS = [
    ("Северный ветер", "Анна Лебедева", "Россия", "2026-09-03", 118, "12+", 7.4, ["Драма", "Приключения"]),
    ("Последний рейс", "Игорь Соколов", "Россия", "2026-09-10", 104, "16+", 6.1, ["Триллер", "Боевик"]),
    ("Кот в большом городе", "Мария Орлова", "Россия", "2026-09-17", 86, "0+", 7.9, ["Мультфильм", "Комедия", "Семейный"]),
    ("Орбита 9", "Daniel Hart", "США", "2026-09-24", 142, "12+", 8.2, ["Фантастика", "Приключения"]),
    ("Тихая гавань", "Claire Moreau", "Франция", "2026-10-01", 97, "16+", 7.0, ["Мелодрама", "Драма"]),
    ("Дом на холме", "James Whitaker", "США", "2026-10-08", 101, "18+", 5.8, ["Ужасы", "Триллер"]),
    ("Шахматист", "Павел Волков", "Россия", "2026-10-08", 126, "12+", 8.0, ["Драма"]),
    ("Пингвины в отпуске", "Tom Fields", "США", "2026-10-15", 89, "6+", 6.6, ["Мультфильм", "Семейный"]),
    ("Код доступа", "Ким Сон Мин", "Южная Корея", "2026-10-15", 114, "16+", 7.6, ["Триллер", "Детектив"]),
    ("Свадьба в декабре", "Ольга Миронова", "Россия", "2026-10-22", 95, "12+", 5.4, ["Комедия", "Мелодрама"]),
    ("Глубина", "Erik Lindqvist", "Швеция", "2026-10-22", 93, "6+", 8.4, ["Документальный"]),
    ("Стальной горизонт", "Mark Bennett", "США", "2026-10-29", 131, "16+", 6.3, ["Боевик", "Фантастика"]),
    ("Дело о синей птице", "Елена Громова", "Россия", "2026-11-05", 109, "12+", 7.2, ["Детектив"]),
    ("Лесные истории", "Хироси Танака", "Япония", "2026-11-05", 92, "0+", 8.7, ["Мультфильм", "Приключения", "Семейный"]),
    ("Полночный экспресс", "Sophie Laurent", "Франция", "2026-11-12", 112, "16+", 6.9, ["Триллер", "Драма"]),
    ("Команда мечты", "Артём Белов", "Россия", "2026-11-12", 103, "6+", 6.0, ["Комедия", "Семейный"]),
    ("Красная пустыня", "Omar Haddad", "Великобритания", "2026-11-19", 137, "18+", 7.7, ["Боевик", "Приключения"]),
    ("Письма издалека", "Ирина Захарова", "Россия", "2026-11-19", 99, "12+", None, ["Мелодрама", "Драма"]),
    ("Тень над озером", "Николай Ершов", "Россия", "2026-11-26", 106, "18+", None, ["Ужасы"]),
    ("Звёздный путь домой", "Laura Chen", "США", "2026-11-26", 118, "6+", None, ["Фантастика", "Семейный"]),
    # Повторный показ классики: премьера давно, но фильм идёт в прокате.
    ("Весна на Заречной", "Пётр Тимофеев", "Россия", "1999-04-01", 98, "0+", 8.1, ["Мелодрама"]),
    ("Космос и мы", "Alan Brooks", "Великобритания", "2019-05-10", 88, "6+", 7.8, ["Документальный", "Фантастика"]),
    # Фильмы, которые так и не вышли в прокат в этой сети.
    ("Город без снов", "Виктор Карпов", "Россия", "2026-12-10", 115, "16+", None, ["Драма", "Фантастика"]),
    ("Хранители маяка", "Fiona Walsh", "Ирландия", "2026-12-17", 102, "12+", None, ["Приключения", "Семейный"]),
]

LOYALTY = [
    (1, "Базовый", 0, 0),
    (2, "Серебро", 12000, 5),
    (3, "Золото", 35000, 10),
    (4, "Платина", 70000, 15),
]

FIRST_M = ["Александр", "Дмитрий", "Максим", "Иван", "Артём", "Никита", "Михаил", "Егор",
           "Андрей", "Илья", "Кирилл", "Павел", "Роман", "Сергей", "Тимур", "Владимир"]
FIRST_F = ["Анна", "Мария", "Елена", "Дарья", "Алина", "Ксения", "Полина", "Екатерина",
           "Виктория", "Софья", "Ольга", "Наталья", "Юлия", "Ирина", "Вера", "Алиса"]
LAST = ["Иванов", "Смирнов", "Кузнецов", "Попов", "Васильев", "Петров", "Соколов",
        "Михайлов", "Новиков", "Фёдоров", "Морозов", "Волков", "Алексеев", "Лебедев",
        "Семёнов", "Егоров", "Павлов", "Козлов", "Степанов", "Николаев", "Орлов",
        "Андреев", "Макаров", "Никитин", "Захаров", "Зайцев", "Соловьёв", "Борисов",
        "Яковлев", "Григорьев", "Романов", "Воробьёв", "Сергеев", "Кузьмин", "Фролов"]
TRANSLIT = str.maketrans({
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh",
    "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
})
COMMENTS_GOOD = ["Отличный фильм, рекомендую", "Пересмотрю ещё раз", "Сильная игра актёров",
                 "Лучшее, что видел в этом году", "Очень красиво снято"]
COMMENTS_BAD = ["Скучно и затянуто", "Ожидал большего", "Сюжет предсказуемый",
                "Ушёл с середины сеанса"]

START = date(2026, 10, 1)
END = date(2026, 11, 30)
SLOTS = ["10:00", "13:20", "16:40", "19:30", "22:10"]
BASE_PRICE = {"standard": 350, "imax": 600, "vip": 900}
SEAT_FACTOR = {"standard": 1.0, "vip": 1.4, "sofa": 2.0}


def full_name(rng, female):
    first = rng.choice(FIRST_F if female else FIRST_M)
    last = rng.choice(LAST) + ("а" if female else "")
    return first, last


def build(path: Path) -> None:
    rng = random.Random(2026)
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)

    con.executemany("INSERT INTO cinemas VALUES (?, ?, ?, ?, ?)", CINEMAS)
    seats_by_hall = {}
    hall_types = {}
    hall_cinema = {}
    for hall_id, (cinema_id, name, hall_type, rows, per_row) in enumerate(HALLS, start=1):
        con.execute("INSERT INTO halls VALUES (?, ?, ?, ?, ?, ?)",
                    (hall_id, cinema_id, name, hall_type, rows, per_row))
        hall_types[hall_id] = hall_type
        hall_cinema[hall_id] = cinema_id
        seats_by_hall[hall_id] = []
        for row in range(1, rows + 1):
            for number in range(1, per_row + 1):
                if hall_type == "vip":
                    seat_type = "vip"
                elif row == rows and hall_type == "standard":
                    seat_type = "sofa"
                elif hall_type == "imax" and rows // 2 <= row <= rows // 2 + 2 and 5 < number <= per_row - 5:
                    seat_type = "vip"
                else:
                    seat_type = "standard"
                cursor = con.execute(
                    "INSERT INTO seats (hall_id, row_no, seat_no, seat_type) VALUES (?, ?, ?, ?)",
                    (hall_id, row, number, seat_type),
                )
                seats_by_hall[hall_id].append((cursor.lastrowid, seat_type))

    con.executemany("INSERT INTO genres (name) VALUES (?)", [(g,) for g in GENRES])
    genre_ids = {g: i for i, g in enumerate(GENRES, start=1)}
    film_quality = {}
    films_meta = []
    for film_id, (title, director, country, premiere, minutes, age, score, genres) in enumerate(FILMS, start=1):
        con.execute("INSERT INTO films VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (film_id, title, director, country, premiere, minutes, age, score))
        for genre in genres:
            con.execute("INSERT INTO film_genres VALUES (?, ?)", (film_id, genre_ids[genre]))
        film_quality[film_id] = score if score is not None else 6.5
        films_meta.append((film_id, date.fromisoformat(premiere), minutes, age, genres))

    con.executemany("INSERT INTO loyalty_levels VALUES (?, ?, ?, ?)", LOYALTY)

    # Сотрудники: управляющий сетью → директора кинотеатров → администраторы → кассиры.
    employees = []

    def hire(cinema_id, position, manager_id, hired_on, salary):
        female = rng.random() < 0.5
        first, last = full_name(rng, female)
        employee_id = len(employees) + 1
        employees.append((employee_id, cinema_id, first, last, position, manager_id, hired_on, salary))
        return employee_id

    ceo = hire(None, "Управляющий сетью", None, "2014-06-01", 320000)
    hire(None, "Финансовый директор", ceo, "2015-02-10", 240000)
    cashiers = {}
    for cinema_id, _name, _city, _address, opened in CINEMAS:
        director = hire(cinema_id, "Директор кинотеатра", ceo, opened, 150000)
        cashiers[cinema_id] = []
        for shift in range(2):
            admin_hired = (date.fromisoformat(opened) + timedelta(days=60 + 200 * shift)).isoformat()
            admin = hire(cinema_id, "Администратор смены", director, admin_hired, 85000)
            for _ in range(rng.randint(2, 3)):
                hired = (date(2023, 1, 1) + timedelta(days=rng.randint(0, 1300))).isoformat()
                cashiers[cinema_id].append(hire(cinema_id, "Кассир", admin, hired, rng.choice([52000, 55000, 58000])))
        hire(cinema_id, "Киномеханик", director, opened, 70000)
    con.executemany("INSERT INTO employees VALUES (?, ?, ?, ?, ?, ?, ?, ?)", employees)

    # Зрители.
    city_weights = [("Москва", 5), ("Казань", 3), ("Новосибирск", 3), ("Санкт-Петербург", 1)]
    cities = [c for c, w in city_weights for _ in range(w)]
    customers = []
    used_emails = set()
    for customer_id in range(1, 1501):
        female = rng.random() < 0.52
        first, last = full_name(rng, female)
        email = None
        if rng.random() < 0.88:
            base = f"{first.lower().translate(TRANSLIT)}.{last.lower().translate(TRANSLIT)}"
            email = f"{base}{customer_id}@example.{rng.choice(['com', 'org', 'net'])}"
            used_emails.add(email)
        phone = None if rng.random() < 0.25 else f"+7 9{rng.randint(10, 99)} {rng.randint(100, 999)}-{rng.randint(10, 99)}-{rng.randint(10, 99)}"
        birth = None if rng.random() < 0.15 else (date(1960, 1, 1) + timedelta(days=rng.randint(0, 17000))).isoformat()
        registered = (date(2021, 1, 1) + timedelta(days=rng.randint(0, 2100))).isoformat()
        customers.append([customer_id, first, last, email, phone, birth, rng.choice(cities), registered, 1])
    home_cinema = {"Москва": 1, "Казань": 2, "Новосибирск": 3, "Санкт-Петербург": 1}
    regulars_by_cinema = {1: [], 2: [], 3: []}
    for row in customers:
        regulars_by_cinema[home_cinema[row[6]]].append(row[0])
    # Часть зрителей зарегистрировалась, но ни разу не купила билет.
    activity = {row[0]: min(rng.paretovariate(2.2), 12) for row in customers}
    inactive = set(rng.sample(sorted(activity), 140))
    for regulars in regulars_by_cinema.values():
        regulars[:] = [c for c in regulars if c not in inactive]

    # Сеансы и билеты.
    screenings = []
    tickets = []
    day = START
    while day <= END:
        weekend = day.weekday() >= 5
        showing = [f for f in films_meta if f[1] <= day <= f[1] + timedelta(days=42)]
        classics = [f for f in films_meta if f[0] in (21, 22)]
        for hall_id, hall_type in hall_types.items():
            slots = SLOTS if hall_type != "vip" else SLOTS[2:]
            for slot in slots:
                if not weekend and slot == "10:00" and rng.random() < 0.5:
                    continue
                if f"{day} {slot}" < "2026-10-01":
                    continue
                candidates = [f for f in showing if not (slot == "10:00" and f[3] == "18+")]
                if slot in ("10:00", "13:20") and rng.random() < 0.3:
                    candidates = classics
                film = rng.choices(candidates, weights=[film_quality[f[0]] ** 2 for f in candidates])[0]
                film_id = film[0]
                fmt = "3D" if hall_type == "imax" or ("Фантастика" in film[4] and rng.random() < 0.5) else "2D"
                price = BASE_PRICE[hall_type] + (150 if weekend else 0) + (100 if slot in ("19:30", "22:10") else 0) - (100 if slot == "10:00" else 0) + (50 if fmt == "3D" and hall_type != "imax" else 0)
                screening_id = len(screenings) + 1
                starts = f"{day.isoformat()} {slot}"
                screenings.append((screening_id, film_id, hall_id, starts, fmt, price))

                freshness = max(0.3, 1 - (day - film[1]).days / 60) if film_id not in (21, 22) else 0.4
                occupancy = {"10:00": 0.08, "13:20": 0.15, "16:40": 0.22, "19:30": 0.38, "22:10": 0.25}[slot]
                occupancy *= (1.5 if weekend else 1) * freshness * (film_quality[film_id] / 7)
                occupancy = min(0.95, occupancy * rng.uniform(0.4, 1.6))
                if rng.random() < 0.04:
                    occupancy = 0
                hall_seats = seats_by_hall[hall_id]
                sold = rng.sample(hall_seats, int(len(hall_seats) * occupancy))
                start_dt = datetime.fromisoformat(starts)
                cinema_id = hall_cinema[hall_id]
                pool = regulars_by_cinema[cinema_id]
                weights = [activity[c] for c in pool]
                for seat_id, seat_type in sold:
                    customer_id = rng.choices(pool, weights=weights)[0] if rng.random() < 0.4 else None
                    online = rng.random() < 0.55
                    seller = None if online else rng.choice(cashiers[cinema_id])
                    minutes_before = rng.randint(10, 60 * 24 * 7) if online else rng.randint(5, 90)
                    sold_at = (start_dt - timedelta(minutes=minutes_before)).strftime("%Y-%m-%d %H:%M:%S")
                    ticket_price = round(price * SEAT_FACTOR[seat_type])
                    status = "refunded" if rng.random() < 0.035 else "paid"
                    tickets.append([None, screening_id, seat_id, customer_id, seller, ticket_price, sold_at, status])
        day += timedelta(days=1)

    con.executemany("INSERT INTO screenings VALUES (?, ?, ?, ?, ?, ?)", screenings)
    # Билеты нумеруются в порядке продажи.
    tickets.sort(key=lambda t: (t[6], t[1], t[2]))
    for ticket_id, ticket in enumerate(tickets, start=1):
        ticket[0] = ticket_id

    # Скидка по уровню: уровень растёт по мере трат (считаем по хронологии).
    spent = {row[0]: rng.choice([0, 0, 0, 1000, 3000, 6000]) for row in customers}
    for ticket in tickets:
        customer_id = ticket[3]
        if customer_id is None:
            continue
        discount = max(l[3] for l in LOYALTY if spent[customer_id] >= l[2])
        ticket[5] = round(ticket[5] * (100 - discount) / 100)
        if ticket[7] == "paid":
            spent[customer_id] += ticket[5]
    for row in customers:
        row[8] = max(l[0] for l in LOYALTY if spent[row[0]] >= l[2])
    con.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", customers)
    con.executemany("INSERT INTO tickets VALUES (?, ?, ?, ?, ?, ?, ?, ?)", tickets)

    # Отзывы оставляют зрители, купившие билет на фильм.
    seen = {}
    screening_film = {s[0]: (s[1], s[3]) for s in screenings}
    for ticket in tickets:
        if ticket[3] is not None and ticket[7] == "paid":
            film_id, starts = screening_film[ticket[1]]
            seen.setdefault((film_id, ticket[3]), starts)
    reviews = []
    for (film_id, customer_id), starts in sorted(seen.items()):
        if rng.random() < 0.3:
            rating = max(1, min(10, round(rng.gauss(film_quality[film_id], 1.6))))
            created = (datetime.fromisoformat(starts) + timedelta(hours=rng.randint(3, 72))).strftime("%Y-%m-%d %H:%M:%S")
            comment = None
            if rng.random() < 0.45:
                comment = rng.choice(COMMENTS_GOOD if rating >= 7 else COMMENTS_BAD)
            reviews.append((len(reviews) + 1, film_id, customer_id, rating, created, comment))
    con.executemany("INSERT INTO reviews VALUES (?, ?, ?, ?, ?, ?)", reviews)

    con.commit()
    con.execute("PRAGMA foreign_keys = ON")
    problems = con.execute("PRAGMA foreign_key_check").fetchall()
    assert not problems, problems
    assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    con.execute("ANALYZE")
    con.commit()
    con.execute("VACUUM")
    for (table,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY rowid"):
        print(f"{table}: {con.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]}")
    con.close()
    print("size MB:", round(path.stat().st_size / 1e6, 2))


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "data/cinema.db"))
