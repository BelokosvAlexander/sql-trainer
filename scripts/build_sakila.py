"""Собирает data/sakila.db из SQL-скриптов jOOQ/sakila (SQLite-версия).

Использование:
    python scripts/build_sakila.py <папка со скриптами> data/sakila.db

В папке должны лежать sqlite-sakila-schema.sql и sqlite-sakila-insert-data.sql
из https://github.com/jOOQ/sakila/tree/main/sqlite-sakila-db. После пересборки
обновите контрольную сумму в app/datasets.py. Подробности — data/SAKILA_LICENSE.md.
"""
import re, sqlite3, sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
schema = (src / "sqlite-sakila-schema.sql").read_text()
# Убираем служебные триггеры last_update (недетерминированы), представления и пустую film_text.
schema = re.sub(r"CREATE TRIGGER.*?\bEND\s*;", "", schema, flags=re.S | re.I)
schema = re.sub(r"CREATE VIEW.*?;", "", schema, flags=re.S | re.I)
schema = re.sub(r"CREATE TABLE film_text.*?\)\s*;", "", schema, flags=re.S | re.I)
schema = schema.replace("BLOB SUB_TYPE TEXT", "TEXT")
# Как в оригинальной MySQL-версии: last_update заполняется автоматически.
schema = re.sub(r"last_update TIMESTAMP NOT NULL", "last_update TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP", schema)
schema = re.sub(r"last_update TIMESTAMP,", "last_update TIMESTAMP DEFAULT CURRENT_TIMESTAMP,", schema)
data = (src / "sqlite-sakila-insert-data.sql").read_text()
data = re.sub(r"DELETE FROM film_text\s*;", "", data, flags=re.I)

if out.exists():
    out.unlink()
con = sqlite3.connect(out)
con.executescript(schema)
con.execute("BEGIN")
con.executescript(data)
con.commit()
con.execute("PRAGMA foreign_keys = ON")
print("fk violations:", con.execute("PRAGMA foreign_key_check").fetchall()[:5])
print("integrity:", con.execute("PRAGMA integrity_check").fetchone()[0])
print("objects:", con.execute("SELECT type, count(*) FROM sqlite_master GROUP BY type").fetchall())
con.execute("VACUUM")
con.close()
print("size MB:", round(out.stat().st_size / 1e6, 2))
