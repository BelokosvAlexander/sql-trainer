import sqlite3
from pathlib import Path

from flask import (
    Blueprint,
    Response,
    current_app,
    flash,
    render_template,
    request,
    session,
    url_for,
)

from . import gamification, repositories
from .comparison import compare_results
from .datasets import DATASETS, get_dataset
from .db import dataset_label, get_schema_tables
from .models import CheckResult
from .sql_runner import run_query, run_script


bp = Blueprint("main", __name__)


def _client_id() -> str:
    return session["client_id"]


def _task_or_404(slug: str):
    task = repositories.get_task(slug)
    if task is None:
        from flask import abort

        abort(404)
    return task


def _render_task(task, *, submitted_sql: str, result=None, check=None, reward=None):
    try:
        tables = get_schema_tables(task["slug"], task["dataset_slug"])
        db_error = None
    except (OSError, sqlite3.Error):
        tables = []
        current_app.logger.exception("Не удалось прочитать схему учебной базы")
        db_error = f"Проверьте файл data/{task['dataset_file']} и повторите попытку."
    client_id = _client_id()
    return render_template(
        "task.html",
        task=task,
        tables=tables,
        submitted_sql=submitted_sql,
        result=result,
        check=check,
        reward=reward,
        tags=repositories.get_task_tags(task["id"]),
        solution_info=repositories.get_solution_info(task["id"], client_id),
        my_attempts=repositories.get_task_attempts(task["id"], client_id),
        neighbours=repositories.get_task_neighbours(task["id"]),
        submitted=request.method == "POST",
        db_error=db_error,
        canonical_path=url_for("main.task_detail", slug=task["slug"]),
        noindex=request.method == "POST",
    )


def _execute(task, sql: str, *, reference: bool = False):
    """Выполняет SQL задания: SELECT — на чтение, скрипт — в песочнице.

    Эталонный запрос не попадает в журнал SQL страницы, чтобы не раскрывать
    решение."""
    dataset = task["dataset_slug"]
    if task["kind"] == "modify":
        return run_script(
            sql,
            task["check_sql"],
            task["row_limit"],
            log_label=None if reference else dataset_label(dataset, "песочница (копия в памяти)"),
            dataset=dataset,
        )
    return run_query(
        sql,
        task["row_limit"],
        log_label=None if reference else dataset_label(dataset),
        dataset=dataset,
    )


def _save_attempt_safely(**attempt) -> None:
    try:
        repositories.save_attempt(**attempt)
    except sqlite3.Error:
        current_app.logger.exception("Не удалось сохранить попытку в служебную базу")
        flash(
            "Запрос обработан, но попытка не сохранена: служебная база временно недоступна.",
            "warning",
        )


@bp.get("/favicon.ico")
def favicon():
    return current_app.send_static_file("favicon.ico")


@bp.get("/robots.txt")
def robots():
    sitemap_url = f"{current_app.config['PUBLIC_BASE_URL']}/sitemap.xml"
    return Response(
        f"User-agent: *\nAllow: /\n\nSitemap: {sitemap_url}\n",
        mimetype="text/plain",
    )


@bp.get("/sitemap.xml")
def sitemap():
    slugs = repositories.get_sitemap_slugs()
    paths = [url_for("main.index"), url_for("main.catalog")]
    for slug in DATASETS:
        paths.append(url_for("main.dataset", slug=slug))
        paths.append(url_for("main.schema", dataset=slug))
    paths.extend(url_for("main.topic", slug=slug) for slug in slugs["topics"])
    paths.extend(url_for("main.task_detail", slug=slug) for slug in slugs["tasks"])
    return Response(
        render_template("sitemap.xml", paths=paths),
        mimetype="application/xml",
    )


@bp.get("/")
def index():
    client_id = _client_id()
    return render_template(
        "index.html",
        datasets=repositories.get_datasets(client_id),
        stats=repositories.get_stats(client_id),
        next_task=repositories.get_next_unsolved(client_id),
    )


@bp.get("/db/<slug>")
def dataset(slug: str):
    client_id = _client_id()
    row = repositories.get_dataset_row(slug, client_id)
    if row is None:
        from flask import abort

        abort(404)
    return render_template(
        "dataset.html",
        dataset=row,
        info=get_dataset(slug),
        topics=repositories.get_topics(client_id, slug),
        next_task=repositories.get_next_unsolved(client_id, slug),
    )


@bp.get("/progress")
def progress():
    client_id = _client_id()
    player = gamification.get_player(client_id)
    return render_template(
        "progress.html",
        player=player,
        streak=gamification.get_streak(client_id),
        levels=gamification.get_levels(),
        stats=repositories.get_stats(client_id),
        recent=repositories.get_recently_solved(client_id),
        xp_rules={
            "per_difficulty": gamification.XP_PER_DIFFICULTY,
            "first_try": gamification.FIRST_TRY_BONUS,
        },
        noindex=True,
    )


@bp.get("/catalog")
def catalog():
    filters = {
        "query": request.args.get("q", "").strip()[:100],
        "topic": request.args.get("topic", "").strip(),
        "tag": request.args.get("tag", "").strip(),
        "difficulty": request.args.get("difficulty", type=int),
        "kind": request.args.get("kind", "").strip(),
        "status": request.args.get("status", "all"),
        "dataset": request.args.get("db", "").strip(),
    }
    if filters["dataset"] not in DATASETS:
        filters["dataset"] = ""
    if filters["status"] not in repositories.CATALOG_STATUSES:
        filters["status"] = "all"
    is_filtered = any(
        value for key, value in filters.items() if key != "status"
    ) or filters["status"] != "all"
    return render_template(
        "catalog.html",
        tasks=repositories.search_tasks(_client_id(), **filters),
        filters=filters,
        topics=repositories.get_topics(_client_id()),
        datasets=repositories.get_datasets(_client_id()),
        tags=repositories.get_tags_with_counts(),
        noindex=is_filtered,
        canonical_path=url_for("main.catalog"),
    )


@bp.get("/topics/<slug>")
def topic(slug: str):
    topic_row = repositories.get_topic(slug, _client_id())
    if topic_row is None:
        from flask import abort

        abort(404)
    tasks = repositories.get_tasks_for_topic(topic_row["id"], _client_id())
    return render_template("topic.html", topic=topic_row, tasks=tasks)


@bp.get("/tasks/<slug>")
def task_detail(slug: str):
    task = _task_or_404(slug)
    attempt_id = request.args.get("attempt", type=int)
    submitted_sql = ""
    if attempt_id is not None:
        submitted_sql = repositories.get_own_attempt_sql(
            attempt_id, task["id"], _client_id()
        ) or ""
    return _render_task(task, submitted_sql=submitted_sql)


@bp.get("/schema", defaults={"dataset": "chinook"})
@bp.get("/schema/<dataset>")
def schema(dataset: str):
    if dataset not in DATASETS:
        from flask import abort

        abort(404)
    info = get_dataset(dataset)
    try:
        tables = get_schema_tables(dataset=dataset)
        db_error = None
    except (OSError, sqlite3.Error):
        tables = []
        current_app.logger.exception("Не удалось прочитать схему учебной базы")
        db_error = f"Проверьте файл data/{info.file_name} и повторите попытку."
    return render_template(
        "schema.html",
        tables=tables,
        db_error=db_error,
        info=info,
        datasets=DATASETS.values(),
        canonical_path=url_for("main.schema", dataset=dataset),
    )


@bp.get("/attempts")
def attempts():
    return render_template(
        "attempts.html",
        attempts=repositories.get_attempts(_client_id()),
        noindex=True,
    )


@bp.post("/tasks/<slug>/run")
def run_task(slug: str):
    task = _task_or_404(slug)
    sql = request.form.get("sql", "")
    result = _execute(task, sql)
    _save_attempt_safely(
        task_id=task["id"],
        client_id=_client_id(),
        sql_text=sql,
        action="run",
        status=result.status,
        is_correct=None,
        row_count=result.row_count,
        result_overflow=result.result_overflow,
        error_message=result.error_message,
        duration_ms=result.duration_ms,
    )
    return _render_task(task, submitted_sql=sql, result=result)


@bp.post("/tasks/<slug>/check")
def check_task(slug: str):
    task = _task_or_404(slug)
    sql = request.form.get("sql", "")
    actual = _execute(task, sql)
    check = None
    status = actual.status
    client_id = _client_id()
    was_solved = repositories.get_solution_info(task["id"], client_id) is not None
    level_before = gamification.get_player(client_id)["level"]

    if actual.status == "ok":
        expected = _execute(task, task["solution_sql"], reference=True)
        if expected.status != "ok" or expected.result_overflow:
            status = "task_config_error"
            check = CheckResult(
                None,
                status,
                "Эталонный запрос настроен неправильно. Обратитесь к администратору.",
            )
        else:
            check = compare_results(actual, expected, bool(task["order_matters"]))
            status = check.status
    else:
        check = CheckResult(
            False,
            actual.status,
            "Решение не проверено: запрос не выполнен. Подробности приведены ниже.",
        )

    _save_attempt_safely(
        task_id=task["id"],
        client_id=_client_id(),
        sql_text=sql,
        action="check",
        status=status,
        is_correct=None if check.is_correct is None else int(check.is_correct),
        row_count=actual.row_count,
        result_overflow=actual.result_overflow,
        error_message=actual.error_message or (None if check.is_correct else check.message),
        duration_ms=actual.duration_ms,
    )
    reward = None
    if check.is_correct and not was_solved:
        info = repositories.get_solution_info(task["id"], client_id)
        if info is not None:
            player = gamification.get_player(client_id)
            reward = {
                "xp": gamification.task_xp(task["difficulty"], info["attempts_to_solve"]),
                "first_try": info["attempts_to_solve"] == 1,
                "player": player,
                "level_up": player["level"] > level_before,
            }
    return _render_task(task, submitted_sql=sql, result=actual, check=check, reward=reward)
