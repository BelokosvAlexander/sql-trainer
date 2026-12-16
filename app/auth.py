"""Регистрация, вход, выход и личный кабинет."""

import re
import secrets
from functools import wraps

from flask import (
    Blueprint,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from . import accounts, repositories
from .accounts import AccountError


bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PASSWORD_MIN_LENGTH = 8
# Хеш для сравнения, когда пользователя нет: время ответа не выдаёт,
# зарегистрирована ли почта.
_DUMMY_HASH = generate_password_hash("timing-protection-placeholder")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            flash("Войдите, чтобы открыть эту страницу.", "info")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = g.get("user")
            if user is None:
                flash("Войдите, чтобы открыть эту страницу.", "info")
                return redirect(url_for("auth.login", next=request.path))
            if user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


@bp.before_app_request
def load_current_user():
    g.user = None
    user_id = session.get("user_id")
    if user_id is None:
        return
    user = accounts.get_user(user_id)
    if user is None:
        session.pop("user_id", None)
        session["client_id"] = secrets.token_urlsafe(24)
        return
    g.user = user
    # История привязана к client_id учётной записи на любом устройстве.
    if session.get("client_id") != user["client_id"]:
        session["client_id"] = user["client_id"]


def _safe_next(target: str | None) -> str:
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("main.index")


def _start_session(user_id: int, client_id: str) -> None:
    session["user_id"] = user_id
    session["client_id"] = client_id
    session["_csrf_token"] = secrets.token_urlsafe(32)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user is not None:
        return redirect(url_for("main.index"))
    form = {
        "email": request.form.get("email", "").strip().lower(),
        "display_name": " ".join(request.form.get("display_name", "").split()),
        "join_code": request.form.get("join_code", request.args.get("code", "")).strip().upper(),
    }
    errors = []
    if request.method == "POST":
        password = request.form.get("password", "")
        if not EMAIL_RE.match(form["email"]) or len(form["email"]) > 254:
            errors.append("Укажите корректный адрес электронной почты.")
        if not 2 <= len(form["display_name"]) <= 60:
            errors.append("Имя должно содержать от 2 до 60 символов.")
        if len(password) < PASSWORD_MIN_LENGTH:
            errors.append(f"Пароль должен содержать не меньше {PASSWORD_MIN_LENGTH} символов.")
        elif password != request.form.get("password_confirm", ""):
            errors.append("Пароли не совпадают.")
        if not errors:
            try:
                user_id = accounts.create_user(
                    email=form["email"],
                    display_name=form["display_name"],
                    password_hash=generate_password_hash(password),
                    client_id=session["client_id"],
                    join_code=form["join_code"],
                )
            except AccountError as error:
                errors.append(str(error))
            else:
                _start_session(user_id, session["client_id"])
                flash("Учётная запись создана. История этого браузера сохранена в ней.", "success")
                created = accounts.get_user(user_id)
                if created is not None and created["role"] == "admin":
                    flash("Вам выданы права администратора: раздел «Админка» в меню.", "success")
                return redirect(url_for("main.index"))
    return render_template(
        "auth/register.html", form=form, errors=errors, noindex=True
    ), (400 if errors else 200)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:
        return redirect(url_for("main.index"))
    email = request.form.get("email", "").strip().lower()
    next_url = request.values.get("next", "")
    error = None
    if request.method == "POST":
        password = request.form.get("password", "")
        user = accounts.get_user_for_login(email) if email else None
        password_hash = user["password_hash"] if user else _DUMMY_HASH
        if check_password_hash(password_hash, password) and user is not None:
            accounts.sign_in(user["id"], user["client_id"], session.get("client_id", ""))
            _start_session(user["id"], user["client_id"])
            flash("Вы вошли в систему.", "success")
            return redirect(_safe_next(next_url))
        error = "Неверная почта или пароль."
    return render_template(
        "auth/login.html", email=email, error=error, next_url=next_url, noindex=True
    ), (400 if error else 200)


@bp.post("/logout")
def logout():
    session.pop("user_id", None)
    # Новый анонимный идентификатор: история учётной записи остаётся в ней.
    session["client_id"] = secrets.token_urlsafe(24)
    session["_csrf_token"] = secrets.token_urlsafe(32)
    flash("Вы вышли из системы.", "info")
    return redirect(url_for("main.index"))


@bp.route("/account", methods=["GET", "POST"])
@login_required
def account():
    user = g.user
    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action == "join_group":
                name = accounts.join_group(user["id"], request.form.get("join_code", ""))
                flash(f"Вы вступили в группу «{name}».", "success")
            elif action == "change_password":
                current = request.form.get("current_password", "")
                new = request.form.get("new_password", "")
                stored = accounts.get_user_for_login(user["email"])
                if not check_password_hash(stored["password_hash"], current):
                    raise AccountError("Текущий пароль указан неверно.")
                if len(new) < PASSWORD_MIN_LENGTH:
                    raise AccountError(
                        f"Новый пароль должен содержать не меньше {PASSWORD_MIN_LENGTH} символов."
                    )
                accounts.change_password(user["id"], generate_password_hash(new))
                flash("Пароль изменён.", "success")
            else:
                abort(400)
        except AccountError as error:
            flash(str(error), "error")
        return redirect(url_for("auth.account"))
    return render_template(
        "auth/account.html",
        stats=repositories.get_stats(session["client_id"]),
        recent_solved=repositories.get_recently_solved(session["client_id"]),
        role_titles=accounts.ROLE_TITLES,
        noindex=True,
    )
