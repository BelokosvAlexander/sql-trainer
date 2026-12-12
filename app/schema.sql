PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS topics (
    id          INTEGER PRIMARY KEY,
    slug        TEXT NOT NULL UNIQUE,
    title       TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    position    INTEGER NOT NULL UNIQUE,
    created_at  TEXT NOT NULL
                DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS tasks (
    id            INTEGER PRIMARY KEY,
    topic_id      INTEGER NOT NULL
                  REFERENCES topics(id) ON DELETE RESTRICT,
    slug          TEXT NOT NULL UNIQUE,
    title         TEXT NOT NULL,
    prompt        TEXT NOT NULL,
    hint          TEXT NOT NULL DEFAULT '',
    difficulty    INTEGER NOT NULL CHECK (difficulty BETWEEN 1 AND 3),
    starter_sql   TEXT NOT NULL DEFAULT '',
    solution_sql  TEXT NOT NULL,
    order_matters INTEGER NOT NULL DEFAULT 0
                  CHECK (order_matters IN (0, 1)),
    row_limit     INTEGER NOT NULL DEFAULT 200
                  CHECK (row_limit BETWEEN 1 AND 200),
    position      INTEGER NOT NULL,
    is_active     INTEGER NOT NULL DEFAULT 1
                  CHECK (is_active IN (0, 1)),
    created_at    TEXT NOT NULL
                DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (topic_id, position)
);

CREATE TABLE IF NOT EXISTS attempts (
    id              INTEGER PRIMARY KEY,
    task_id         INTEGER NOT NULL
                    REFERENCES tasks(id) ON DELETE RESTRICT,
    client_id       TEXT NOT NULL,
    sql_text        TEXT NOT NULL,
    action          TEXT NOT NULL CHECK (action IN ('run', 'check')),
    status          TEXT NOT NULL CHECK (status IN (
        'ok', 'correct', 'incorrect', 'sql_error',
        'rejected', 'limit_exceeded', 'timeout', 'task_config_error'
    )),
    is_correct      INTEGER
                    CHECK (is_correct IN (0, 1) OR is_correct IS NULL),
    row_count       INTEGER,
    result_overflow INTEGER NOT NULL DEFAULT 0
                    CHECK (result_overflow IN (0, 1)),
    error_message   TEXT,
    duration_ms     INTEGER,
    created_at      TEXT NOT NULL
                    DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_tasks_topic_position
    ON tasks(topic_id, position);

CREATE INDEX IF NOT EXISTS idx_attempts_client_created
    ON attempts(client_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_attempts_task_created
    ON attempts(task_id, created_at DESC);
