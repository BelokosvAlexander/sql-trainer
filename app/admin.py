"""Админ-панель: задания, темы, статьи, комментарии, группы, пользователи, журнал и консоль."""

import re
import sqlite3

from flask import (
    Blueprint,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from .datasets import DATASETS
from . import accounts, catalog_admin, comments, theory
from .accounts import AccountError
from .auth import role_required
from .sql_runner import run_app_query


bp = Blueprint("admin", __name__, url_prefix="/admin")

STAFF = ("admin",)
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

CONSOLE_EXAMPLES = [
    (
        "Статистика заданий из представления",
        "SELECT title, attempt_count, correct_count, solver_count\n"
        "FROM v_task_stats\nORDER BY attempt_count DESC\nLIMIT 10;",
    ),
    (
        "Прогресс пользователей",
        "SELECT display_name, group_name, solved_count, attempt_count\n"
        "FROM v_user_progress\nORDER BY solved_count DESC;",
    ),
    (
        "Последние записи журнала, созданные триггерами",
        "SELECT created_at, table_name, action, details\n"
        "FROM audit_log\nORDER BY id DESC\nLIMIT 20;",
    ),
    (
        "Триггеры, представления и индексы схемы",
        "SELECT type, name, tbl_name\nFROM sqlite_master\n"
        "WHERE type IN ('trigger', 'view', 'index') AND name NOT LIKE 'sqlite_%'\n"
        "ORDER BY type, name;",
    ),
]


@bp.get("/")
@role_required(*STAFF)
def dashboard():
    return render_template(
        "admin/dashboard.html",
        counts=catalog_admin.get_dashboard_counts(),
        audit=catalog_admin.get_audit_log(limit=8),
        noindex=True,
    )


# --------------------------------------------------------------------- задания

@bp.get("/tasks")
@role_required(*STAFF)
def tasks():
    return render_template(
        "admin/tasks.html",
        tasks=catalog_admin.get_all_tasks(),
        noindex=True,
    )


def _task_form_from_request() -> dict:
    form = {
        "topic_id": request.form.get("topic_id", type=int),
        "slug": request.form.get("slug", "").strip().lower(),
        "title": request.form.get("title", "").strip(),
        "prompt": request.form.get("prompt", "").strip(),
        "hint": request.form.get("hint", "").strip(),
        "difficulty": request.form.get("difficulty", type=int),
        "kind": request.form.get("kind", "query"),
        "starter_sql": request.form.get("starter_sql", "").strip(),
        "solution_sql": request.form.get("solution_sql", "").strip(),
        "check_sql": request.form.get("check_sql", "").strip(),
        "order_matters": 1 if request.form.get("order_matters") else 0,
    }
    return form


def _validate_task_form(form: dict) -> list[str]:
    errors = []
    if not SLUG_RE.match(form["slug"]) or len(form["slug"]) > 80:
        errors.append("Адрес (slug): латиница в нижнем регистре, цифры и дефисы.")
    if not 3 <= len(form["title"]) <= 120:
        errors.append("Название: от 3 до 120 символов.")
    if len(form["prompt"]) < 10:
        errors.append("Опишите условие задания (не меньше 10 символов).")
    if form["difficulty"] not in (1, 2, 3):
        errors.append("Выберите сложность.")
    if form["kind"] not in ("query", "modify"):
        errors.append("Неизвестный тип задания.")
    if not form["solution_sql"]:
        errors.append("Укажите эталонное решение.")
    if form["kind"] == "modify" and not form["check_sql"]:
        errors.append("Для задания-песочницы нужен проверочный SELECT.")
    if catalog_admin.get_topic(form["topic_id"]) is None:
        errors.append("Выберите тему.")
    return errors


def _render_task_form(form, errors, task=None, preview=None, status=200):
    return render_template(
        "admin/task_form.html",
        form=form,
        errors=errors,
        task=task,
        preview=preview,
        topics=catalog_admin.get_topics(),
        noindex=True,
    ), status


@bp.route("/tasks/new", methods=["GET", "POST"])
@role_required(*STAFF)
def task_new():
    if request.method == "GET":
        form = {
            "topic_id": request.args.get("topic_id", type=int),
            "slug": "", "title": "", "prompt": "", "hint": "",
            "difficulty": 1, "kind": "query", "starter_sql": "",
            "solution_sql": "", "check_sql": "", "order_matters": 1,
        }
        return _render_task_form(form, [])
    form = _task_form_from_request()
    errors = _validate_task_form(form)
    preview = None
    if not errors:
        preview = catalog_admin.verify_solution(form)
        if preview.status != "ok":
            errors.append(f"Эталонное решение не выполнилось: {preview.error_message}")
    if not errors:
        try:
            task_id = catalog_admin.save_task(form, task_id=None)
        except catalog_admin.CatalogError as error:
            errors.append(str(error))
        else:
            flash("Задание создано и проверено на учебной базе.", "success")
            return redirect(url_for("admin.task_edit", task_id=task_id))
    return _render_task_form(form, errors, preview=preview, status=400)


@bp.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
@role_required(*STAFF)
def task_edit(task_id: int):
    task = catalog_admin.get_task_by_id(task_id)
    if task is None:
        abort(404)
    if request.method == "GET":
        form = {key: task[key] for key in (
            "topic_id", "slug", "title", "prompt", "hint", "difficulty", "kind",
            "starter_sql", "solution_sql", "order_matters",
        )}
        form["check_sql"] = task["check_sql"] or ""
        return _render_task_form(form, [], task=task)
    form = _task_form_from_request()
    errors = _validate_task_form(form)
    preview = None
    if not errors:
        preview = catalog_admin.verify_solution(form)
        if preview.status != "ok":
            errors.append(f"Эталонное решение не выполнилось: {preview.error_message}")
    if not errors:
        try:
            catalog_admin.save_task(form, task_id=task_id)
        except catalog_admin.CatalogError as error:
            errors.append(str(error))
        else:
            flash("Изменения сохранены.", "success")
            return redirect(url_for("admin.task_edit", task_id=task_id))
    return _render_task_form(form, errors, task=task, preview=preview, status=400)


@bp.post("/tasks/<int:task_id>/toggle")
@role_required(*STAFF)
def task_toggle(task_id: int):
    title, is_active = catalog_admin.toggle_task(task_id)
    if title is None:
        abort(404)
    flash(
        f"Задание «{title}» {'восстановлено' if is_active else 'перенесено в архив'}.",
        "success",
    )
    return redirect(url_for("admin.tasks"))


@bp.post("/tasks/<int:task_id>/delete")
@role_required(*STAFF)
def task_delete(task_id: int):
    try:
        title = catalog_admin.delete_task(task_id)
    except catalog_admin.CatalogError as error:
        flash(str(error), "error")
    else:
        if title is None:
            abort(404)
        flash(f"Задание «{title}» удалено.", "success")
    return redirect(url_for("admin.tasks"))


# ------------------------------------------------------------------------ темы

@bp.route("/topics", methods=["GET", "POST"])
@role_required(*STAFF)
def topics():
    if request.method == "POST":
        slug = request.form.get("slug", "").strip().lower()
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        dataset = request.form.get("dataset", "chinook")
        if dataset not in DATASETS:
            flash("Выберите учебную базу из списка.", "error")
        elif not SLUG_RE.match(slug) or not 3 <= len(title) <= 80:
            flash("Укажите адрес темы (латиница, цифры, дефисы) и название от 3 символов.", "error")
        else:
            try:
                catalog_admin.create_topic(slug, title, description, dataset)
            except catalog_admin.CatalogError as error:
                flash(str(error), "error")
            else:
                flash(f"Тема «{title}» создана.", "success")
        return redirect(url_for("admin.topics"))
    return render_template(
        "admin/topics.html",
        topics=catalog_admin.get_topics(),
        datasets=catalog_admin.get_datasets(),
        noindex=True,
    )


# ---------------------------------------------------------------------- группы

# ------------------------------------------------------------- статьи теории

@bp.get("/articles")
@role_required(*STAFF)
def articles():
    return render_template(
        "admin/articles.html", articles=theory.get_articles(), noindex=True
    )


@bp.route("/articles/<slug>/edit", methods=["GET", "POST"])
@role_required(*STAFF)
def article_edit(slug: str):
    article = theory.get_article(slug)
    if article is None:
        abort(404)
    form = {
        "title": article["title"],
        "summary": article["summary"],
        "body": article["body"],
    }
    errors = []
    if request.method == "POST":
        form = {key: request.form.get(key, "").strip() for key in form}
        if not 3 <= len(form["title"]) <= 120:
            errors.append("Заголовок — от 3 до 120 символов.")
        if len(form["summary"]) > 300:
            errors.append("Краткое описание — не длиннее 300 символов.")
        if not 20 <= len(form["body"]) <= 50000:
            errors.append("Текст статьи — от 20 до 50 000 символов.")
        if not errors:
            theory.update_article(article["id"], form["title"], form["summary"], form["body"])
            flash("Статья сохранена. Встроенный текст из кода больше её не перезапишет.", "success")
            return redirect(url_for("main.theory_article", slug=slug))
    return render_template(
        "admin/article_form.html",
        article=article,
        form=form,
        errors=errors,
        preview=theory.render_article(form["body"]),
        noindex=True,
    )


# ---------------------------------------------------------------- комментарии

@bp.get("/comments")
@role_required(*STAFF)
def comment_list():
    return render_template(
        "admin/comments.html", comments=comments.get_recent_comments(), noindex=True
    )


@bp.post("/comments/<int:comment_id>/toggle")
@role_required(*STAFF)
def comment_toggle(comment_id: int):
    comment = comments.get_comment(comment_id)
    if comment is None:
        abort(404)
    comments.set_hidden(comment_id, not comment["is_hidden"])
    flash("Комментарий скрыт." if not comment["is_hidden"] else "Комментарий снова виден.", "success")
    target = request.form.get("next")
    if target == "task":
        return redirect(url_for("main.task_detail", slug=comment["task_slug"]) + "#discussion")
    return redirect(url_for("admin.comment_list"))


@bp.route("/groups", methods=["GET", "POST"])
@role_required(*STAFF)
def groups():
    if request.method == "POST":
        name = " ".join(request.form.get("name", "").split())
        try:
            code = accounts.create_group(name, g.user["id"])
        except AccountError as error:
            flash(str(error), "error")
        else:
            flash(f"Группа «{name}» создана. Код для студентов: {code}", "success")
        return redirect(url_for("admin.groups"))
    return render_template(
        "admin/groups.html", groups=accounts.get_groups(), noindex=True
    )


@bp.get("/groups/<int:group_id>")
@role_required(*STAFF)
def group_detail(group_id: int):
    group = accounts.get_group(group_id)
    if group is None:
        abort(404)
    return render_template(
        "admin/group_detail.html",
        group=group,
        members=accounts.get_group_members(group_id),
        total_tasks=catalog_admin.get_dashboard_counts()["active_tasks"],
        noindex=True,
    )


# ---------------------------------------------------------------- пользователи

@bp.route("/users", methods=["GET", "POST"])
@role_required("admin")
def users():
    if request.method == "POST":
        try:
            accounts.set_role(
                request.form.get("user_id", type=int),
                request.form.get("role", ""),
            )
        except AccountError as error:
            flash(str(error), "error")
        else:
            flash("Роль изменена.", "success")
        return redirect(url_for("admin.users"))
    return render_template(
        "admin/users.html",
        users=accounts.get_users(),
        roles=accounts.ROLES,
        role_titles=accounts.ROLE_TITLES,
        noindex=True,
    )


# ---------------------------------------------------------------- журнал и SQL

@bp.get("/audit")
@role_required(*STAFF)
def audit():
    return render_template(
        "admin/audit.html", entries=catalog_admin.get_audit_log(limit=200), noindex=True
    )


@bp.route("/console", methods=["GET", "POST"])
@role_required("admin")
def console():
    sql = request.form.get("sql", "")
    example = request.args.get("example", type=int)
    if request.method == "GET" and example is not None and 0 <= example < len(CONSOLE_EXAMPLES):
        sql = CONSOLE_EXAMPLES[example][1]
    result = run_app_query(sql) if request.method == "POST" else None
    return render_template(
        "admin/console.html",
        sql=sql,
        result=result,
        examples=CONSOLE_EXAMPLES,
        noindex=True,
    )


@bp.errorhandler(sqlite3.IntegrityError)
def integrity_error(error):  # pragma: no cover - защитная сетка
    flash(str(error), "error")
    return redirect(request.referrer or url_for("admin.dashboard"))
