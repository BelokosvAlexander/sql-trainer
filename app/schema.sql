-- Служебная база тренажёра (instance/app.db).
-- Скрипт идемпотентен: таблицы создаются один раз, а представления
-- и триггеры пересоздаются при каждом запуске, чтобы схема всегда
-- соответствовала коду. Пользовательский SQL к этой базе не допускается.

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------------
-- Таблицы
-- ---------------------------------------------------------------------------

-- Учебные базы (файлы SQLite в data/), на которых решаются задания.
CREATE TABLE IF NOT EXISTS datasets (
    id          INTEGER PRIMARY KEY,
    slug        TEXT NOT NULL UNIQUE
                CHECK (slug GLOB '[a-z]*' AND length(slug) BETWEEN 2 AND 40),
    title       TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 2 AND 60),
    subtitle    TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    file_name   TEXT NOT NULL UNIQUE CHECK (file_name LIKE '%.db'),
    position    INTEGER NOT NULL UNIQUE
);

-- Статьи раздела «Теория». Встроенные статьи (source = 'seed') обновляются
-- из кода, отредактированные в админ-панели получают source = 'custom'.
CREATE TABLE IF NOT EXISTS articles (
    id          INTEGER PRIMARY KEY,
    slug        TEXT NOT NULL UNIQUE
                CHECK (slug GLOB '[a-z]*' AND length(slug) BETWEEN 2 AND 60),
    title       TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 3 AND 120),
    summary     TEXT NOT NULL DEFAULT '' CHECK (length(summary) <= 300),
    body        TEXT NOT NULL CHECK (length(body) BETWEEN 20 AND 50000),
    position    INTEGER NOT NULL UNIQUE,
    source      TEXT NOT NULL DEFAULT 'seed'
                CHECK (source IN ('seed', 'custom')),
    updated_at  TEXT NOT NULL
                DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS topics (
    id          INTEGER PRIMARY KEY,
    -- Статья с теорией по теме (одна статья на тему в обеих базах).
    article_id  INTEGER REFERENCES articles(id) ON DELETE SET NULL,
    -- NULL допускается только у старых баз до миграции; триггеры ниже
    -- запрещают новые темы без учебной базы.
    dataset_id  INTEGER REFERENCES datasets(id) ON DELETE RESTRICT,
    slug        TEXT NOT NULL UNIQUE,
    title       TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    position    INTEGER NOT NULL UNIQUE,
    source      TEXT NOT NULL DEFAULT 'seed'
                CHECK (source IN ('seed', 'custom')),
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
    source        TEXT NOT NULL DEFAULT 'seed'
                  CHECK (source IN ('seed', 'custom')),
    -- query: SELECT на чтение; modify: скрипт в песочнице + проверочный запрос
    kind          TEXT NOT NULL DEFAULT 'query'
                  CHECK (kind IN ('query', 'modify')),
    check_sql     TEXT,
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

-- Учебные группы. Студент вступает в группу по коду приглашения.
CREATE TABLE IF NOT EXISTS study_groups (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL UNIQUE
               CHECK (length(trim(name)) BETWEEN 2 AND 80),
    join_code  TEXT NOT NULL UNIQUE
               CHECK (join_code = upper(join_code) AND length(join_code) = 8),
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL
               DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

-- Учётные записи. client_id связывает пользователя с историей попыток:
-- тот же идентификатор хранится в подписанной сессии браузера.
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE
                  CHECK (email = lower(trim(email)) AND email LIKE '%_@_%._%'),
    display_name  TEXT NOT NULL
                  CHECK (length(trim(display_name)) BETWEEN 2 AND 60),
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'student'
                  CHECK (role IN ('student', 'admin')),
    group_id      INTEGER REFERENCES study_groups(id) ON DELETE SET NULL,
    client_id     TEXT NOT NULL UNIQUE,
    created_at    TEXT NOT NULL
                  DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    last_login_at TEXT
);

-- Теги SQL-конструкций и связь «многие ко многим» с заданиями.
CREATE TABLE IF NOT EXISTS tags (
    id    INTEGER PRIMARY KEY,
    slug  TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS task_tags (
    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (task_id, tag_id)
) WITHOUT ROWID;

-- Первое верное решение каждого задания. Заполняется только триггером.
CREATE TABLE IF NOT EXISTS solved_tasks (
    client_id         TEXT NOT NULL,
    task_id           INTEGER NOT NULL
                      REFERENCES tasks(id) ON DELETE RESTRICT,
    attempt_id        INTEGER NOT NULL
                      REFERENCES attempts(id) ON DELETE RESTRICT,
    attempts_to_solve INTEGER NOT NULL CHECK (attempts_to_solve >= 1),
    solved_at         TEXT NOT NULL,
    PRIMARY KEY (client_id, task_id)
);

-- Журнал изменений каталога и учётных записей. Заполняется триггерами.
-- Уровни игрока: порог опыта и звание. Заполняется из app/gamification.py.
CREATE TABLE IF NOT EXISTS levels (
    level   INTEGER PRIMARY KEY CHECK (level >= 1),
    title   TEXT    NOT NULL UNIQUE CHECK (length(title) BETWEEN 2 AND 40),
    min_xp  INTEGER NOT NULL UNIQUE CHECK (min_xp >= 0)
);

-- Обсуждение заданий. Писать могут только зарегистрированные пользователи;
-- комментарий с решением прячется под спойлер, администратор может скрыть любой.
CREATE TABLE IF NOT EXISTS task_comments (
    id         INTEGER PRIMARY KEY,
    task_id    INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body       TEXT NOT NULL CHECK (length(trim(body)) BETWEEN 2 AND 2000),
    is_spoiler INTEGER NOT NULL DEFAULT 0 CHECK (is_spoiler IN (0, 1)),
    is_hidden  INTEGER NOT NULL DEFAULT 0 CHECK (is_hidden IN (0, 1)),
    created_at TEXT NOT NULL
               DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS audit_log (
    id         INTEGER PRIMARY KEY,
    table_name TEXT NOT NULL,
    record_id  INTEGER NOT NULL,
    action     TEXT NOT NULL CHECK (action IN ('insert', 'update', 'delete')),
    details    TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
               DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

-- ---------------------------------------------------------------------------
-- Индексы
-- ---------------------------------------------------------------------------

CREATE INDEX IF NOT EXISTS idx_task_comments_task
    ON task_comments(task_id, created_at);

CREATE INDEX IF NOT EXISTS idx_task_comments_user
    ON task_comments(user_id, created_at);

CREATE INDEX IF NOT EXISTS idx_topics_dataset
    ON topics(dataset_id, position);

CREATE INDEX IF NOT EXISTS idx_tasks_topic_position
    ON tasks(topic_id, position);

CREATE INDEX IF NOT EXISTS idx_attempts_client_created
    ON attempts(client_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_attempts_task_created
    ON attempts(task_id, created_at DESC);

-- Частичный индекс: только верные решения, по ним строится прогресс.
CREATE INDEX IF NOT EXISTS idx_attempts_correct
    ON attempts(client_id, task_id) WHERE is_correct = 1;

CREATE INDEX IF NOT EXISTS idx_users_group
    ON users(group_id);

CREATE INDEX IF NOT EXISTS idx_task_tags_tag
    ON task_tags(tag_id);

CREATE INDEX IF NOT EXISTS idx_solved_tasks_task
    ON solved_tasks(task_id);

CREATE INDEX IF NOT EXISTS idx_audit_log_created
    ON audit_log(created_at DESC);

-- ---------------------------------------------------------------------------
-- Представления
-- ---------------------------------------------------------------------------

DROP VIEW IF EXISTS v_task_stats;
CREATE VIEW v_task_stats AS
SELECT t.id                                         AS task_id,
       t.slug,
       t.title,
       p.title                                      AS topic_title,
       t.difficulty,
       COUNT(a.id)                                  AS attempt_count,
       SUM(CASE WHEN a.action = 'check' THEN 1 ELSE 0 END) AS check_count,
       SUM(CASE WHEN a.is_correct = 1 THEN 1 ELSE 0 END)   AS correct_count,
       COUNT(DISTINCT a.client_id)                  AS client_count,
       (SELECT COUNT(*) FROM solved_tasks s WHERE s.task_id = t.id) AS solver_count,
       ROUND(AVG(a.duration_ms), 1)                 AS avg_duration_ms
FROM tasks AS t
JOIN topics AS p ON p.id = t.topic_id
LEFT JOIN attempts AS a ON a.task_id = t.id
WHERE t.is_active = 1
GROUP BY t.id;

-- Опыт за решённые задания: 10 XP за каждую единицу сложности
-- и бонус 5 XP за решение с первой проверки.
DROP VIEW IF EXISTS v_client_xp;
CREATE VIEW v_client_xp AS
SELECT
    s.client_id,
    COUNT(*) AS solved_count,
    SUM(CASE WHEN s.attempts_to_solve = 1 THEN 1 ELSE 0 END) AS first_try_count,
    SUM(t.difficulty * 10
        + CASE WHEN s.attempts_to_solve = 1 THEN 5 ELSE 0 END) AS xp
FROM solved_tasks AS s
JOIN tasks AS t ON t.id = s.task_id
GROUP BY s.client_id;

DROP VIEW IF EXISTS v_user_progress;
CREATE VIEW v_user_progress AS
SELECT u.id                AS user_id,
       u.display_name,
       u.email,
       u.role,
       u.group_id,
       g.name              AS group_name,
       (SELECT COUNT(*) FROM solved_tasks s
        JOIN tasks t ON t.id = s.task_id AND t.is_active = 1
        WHERE s.client_id = u.client_id)              AS solved_count,
       (SELECT COUNT(*) FROM attempts a
        WHERE a.client_id = u.client_id)              AS attempt_count,
       (SELECT MAX(a.created_at) FROM attempts a
        WHERE a.client_id = u.client_id)              AS last_activity_at
FROM users AS u
LEFT JOIN study_groups AS g ON g.id = u.group_id;

-- ---------------------------------------------------------------------------
-- Триггеры
-- ---------------------------------------------------------------------------

-- 1. Первое верное решение фиксируется в solved_tasks вместе с числом попыток.
DROP TRIGGER IF EXISTS trg_attempts_record_solution;
CREATE TRIGGER trg_attempts_record_solution
AFTER INSERT ON attempts
WHEN NEW.is_correct = 1
BEGIN
    INSERT OR IGNORE INTO solved_tasks (
        client_id, task_id, attempt_id, attempts_to_solve, solved_at
    )
    VALUES (
        NEW.client_id,
        NEW.task_id,
        NEW.id,
        (SELECT COUNT(*) FROM attempts
         WHERE client_id = NEW.client_id AND task_id = NEW.task_id
           AND action = 'check'),
        NEW.created_at
    );
END;

-- 2. История попыток неизменяема: разрешена только смена владельца
--    (перенос анонимной истории в учётную запись при входе).
DROP TRIGGER IF EXISTS trg_attempts_immutable;
CREATE TRIGGER trg_attempts_immutable
BEFORE UPDATE ON attempts
WHEN OLD.task_id IS NOT NEW.task_id
  OR OLD.sql_text IS NOT NEW.sql_text
  OR OLD.action IS NOT NEW.action
  OR OLD.status IS NOT NEW.status
  OR OLD.is_correct IS NOT NEW.is_correct
  OR OLD.created_at IS NOT NEW.created_at
BEGIN
    SELECT RAISE(ABORT, 'История попыток не редактируется');
END;

-- Скрытие и удаление комментариев попадают в журнал изменений.
DROP TRIGGER IF EXISTS trg_comments_audit_hide;
CREATE TRIGGER trg_comments_audit_hide
AFTER UPDATE OF is_hidden ON task_comments
WHEN OLD.is_hidden IS NOT NEW.is_hidden
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, details)
    VALUES ('task_comments', NEW.id, 'update',
            CASE NEW.is_hidden WHEN 1 THEN 'Комментарий скрыт' ELSE 'Комментарий снова показан' END
            || ' (задание ' || (SELECT slug FROM tasks WHERE id = NEW.task_id) || ')');
END;

DROP TRIGGER IF EXISTS trg_comments_audit_delete;
CREATE TRIGGER trg_comments_audit_delete
AFTER DELETE ON task_comments
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, details)
    VALUES ('task_comments', OLD.id, 'delete',
            'Комментарий удалён (задание '
            || COALESCE((SELECT slug FROM tasks WHERE id = OLD.task_id), '?') || ')');
END;

-- Дата изменения статьи обновляется автоматически.
DROP TRIGGER IF EXISTS trg_articles_touch;
CREATE TRIGGER trg_articles_touch
AFTER UPDATE OF title, summary, body ON articles
BEGIN
    UPDATE articles
    SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    WHERE id = NEW.id;
END;

-- Каждая тема относится к одной учебной базе.
DROP TRIGGER IF EXISTS trg_topics_require_dataset;
CREATE TRIGGER trg_topics_require_dataset
BEFORE INSERT ON topics
WHEN NEW.dataset_id IS NULL
BEGIN
    SELECT RAISE(ABORT, 'Тема должна относиться к учебной базе');
END;

DROP TRIGGER IF EXISTS trg_topics_keep_dataset;
CREATE TRIGGER trg_topics_keep_dataset
BEFORE UPDATE OF dataset_id ON topics
WHEN NEW.dataset_id IS NULL
BEGIN
    SELECT RAISE(ABORT, 'Тема должна относиться к учебной базе');
END;

-- 3. Задание с попытками нельзя удалить — только перенести в архив.
DROP TRIGGER IF EXISTS trg_tasks_protect_delete;
CREATE TRIGGER trg_tasks_protect_delete
BEFORE DELETE ON tasks
WHEN EXISTS (SELECT 1 FROM attempts WHERE task_id = OLD.id)
BEGIN
    SELECT RAISE(ABORT, 'У задания есть попытки: удаление запрещено, используйте архив');
END;

-- 4. Задание-песочница обязано иметь проверочный запрос, обычное — нет.
DROP TRIGGER IF EXISTS trg_tasks_check_sql_insert;
CREATE TRIGGER trg_tasks_check_sql_insert
BEFORE INSERT ON tasks
WHEN (NEW.kind = 'modify' AND (NEW.check_sql IS NULL OR trim(NEW.check_sql) = ''))
  OR (NEW.kind = 'query' AND NEW.check_sql IS NOT NULL)
BEGIN
    SELECT RAISE(ABORT, 'Проверочный запрос нужен только заданиям на изменение данных');
END;

DROP TRIGGER IF EXISTS trg_tasks_check_sql_update;
CREATE TRIGGER trg_tasks_check_sql_update
BEFORE UPDATE OF kind, check_sql ON tasks
WHEN (NEW.kind = 'modify' AND (NEW.check_sql IS NULL OR trim(NEW.check_sql) = ''))
  OR (NEW.kind = 'query' AND NEW.check_sql IS NOT NULL)
BEGIN
    SELECT RAISE(ABORT, 'Проверочный запрос нужен только заданиям на изменение данных');
END;

-- 5. Журнал изменений каталога заданий.
DROP TRIGGER IF EXISTS trg_tasks_audit_insert;
CREATE TRIGGER trg_tasks_audit_insert
AFTER INSERT ON tasks
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, details)
    VALUES ('tasks', NEW.id, 'insert', 'Создано задание «' || NEW.title || '»');
END;

DROP TRIGGER IF EXISTS trg_tasks_audit_update;
CREATE TRIGGER trg_tasks_audit_update
AFTER UPDATE ON tasks
WHEN OLD.title IS NOT NEW.title
  OR OLD.prompt IS NOT NEW.prompt
  OR OLD.solution_sql IS NOT NEW.solution_sql
  OR OLD.difficulty IS NOT NEW.difficulty
  OR OLD.topic_id IS NOT NEW.topic_id
  OR OLD.is_active IS NOT NEW.is_active
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, details)
    VALUES (
        'tasks', NEW.id, 'update',
        CASE
            WHEN OLD.is_active = 1 AND NEW.is_active = 0
                THEN 'Задание «' || NEW.title || '» перенесено в архив'
            WHEN OLD.is_active = 0 AND NEW.is_active = 1
                THEN 'Задание «' || NEW.title || '» восстановлено из архива'
            ELSE 'Изменено задание «' || NEW.title || '»'
        END
    );
END;

DROP TRIGGER IF EXISTS trg_tasks_audit_delete;
CREATE TRIGGER trg_tasks_audit_delete
AFTER DELETE ON tasks
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, details)
    VALUES ('tasks', OLD.id, 'delete', 'Удалено задание «' || OLD.title || '»');
END;

-- 6. В системе всегда остаётся хотя бы один администратор.
DROP TRIGGER IF EXISTS trg_users_keep_last_admin;
CREATE TRIGGER trg_users_keep_last_admin
BEFORE UPDATE OF role ON users
WHEN OLD.role = 'admin' AND NEW.role <> 'admin'
 AND (SELECT COUNT(*) FROM users WHERE role = 'admin') = 1
BEGIN
    SELECT RAISE(ABORT, 'Нельзя снять роль с последнего администратора');
END;

DROP TRIGGER IF EXISTS trg_users_keep_last_admin_delete;
CREATE TRIGGER trg_users_keep_last_admin_delete
BEFORE DELETE ON users
WHEN OLD.role = 'admin'
 AND (SELECT COUNT(*) FROM users WHERE role = 'admin') = 1
BEGIN
    SELECT RAISE(ABORT, 'Нельзя удалить последнего администратора');
END;

-- 7. Журнал регистраций и смены ролей.
DROP TRIGGER IF EXISTS trg_users_audit_insert;
CREATE TRIGGER trg_users_audit_insert
AFTER INSERT ON users
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, details)
    VALUES ('users', NEW.id, 'insert',
            'Зарегистрирован пользователь ' || NEW.display_name
            || ' (роль: ' || NEW.role || ')');
END;

DROP TRIGGER IF EXISTS trg_users_audit_role;
CREATE TRIGGER trg_users_audit_role
AFTER UPDATE OF role ON users
WHEN OLD.role IS NOT NEW.role
BEGIN
    INSERT INTO audit_log (table_name, record_id, action, details)
    VALUES ('users', NEW.id, 'update',
            'Роль ' || NEW.display_name || ': ' || OLD.role || ' → ' || NEW.role);
END;

-- 8. Код группы нельзя менять после создания: студенты уже им пользовались.
DROP TRIGGER IF EXISTS trg_groups_code_readonly;
CREATE TRIGGER trg_groups_code_readonly
BEFORE UPDATE OF join_code ON study_groups
WHEN OLD.join_code IS NOT NEW.join_code
BEGIN
    SELECT RAISE(ABORT, 'Код группы нельзя изменить');
END;
