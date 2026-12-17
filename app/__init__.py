import hmac
import os
import secrets
import sqlite3
from datetime import timedelta
from pathlib import Path

import click
from flask import Flask, abort, redirect, render_template, request, session
from werkzeug.exceptions import SecurityError
from werkzeug.middleware.proxy_fix import ProxyFix

from .datasets import default_paths, get_dataset
from . import db


def _environment_flag(name: str, default: bool = False) -> bool:
    configured = os.environ.get(name)
    if configured is None:
        return default
    normalized = configured.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise RuntimeError(
        f"{name} должен иметь значение true/false, 1/0, yes/no или on/off."
    )


def _trusted_hosts() -> list[str] | None:
    configured = os.environ.get("TRUSTED_HOSTS", "")
    hosts = [host.strip() for host in configured.split(",") if host.strip()]
    return hosts or None


def _read_secret_key(key_path: Path) -> str:
    key = key_path.read_text(encoding="utf-8").strip()
    if len(key) < 32:
        raise RuntimeError(
            f"Файл {key_path} содержит слишком короткий ключ. "
            "Восстановите файл из резервной копии или удалите только этот ключ."
        )
    if os.name == "posix":
        mode = key_path.stat().st_mode & 0o777
        if mode & 0o077:
            raise RuntimeError(
                f"Файл {key_path} доступен другим пользователям. "
                "Установите права 600."
            )
    return key


def _secret_key(instance_path: Path) -> str:
    configured = os.environ.get("SECRET_KEY")
    if configured:
        if len(configured) < 32:
            raise RuntimeError("SECRET_KEY должен содержать не менее 32 символов.")
        return configured
    key_path = instance_path / "secret_key"
    try:
        return _read_secret_key(key_path)
    except FileNotFoundError:
        pass

    key = secrets.token_hex(32)
    try:
        descriptor = os.open(
            key_path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
    except FileExistsError:
        return _read_secret_key(key_path)
    with os.fdopen(descriptor, "w", encoding="utf-8") as key_file:
        key_file.write(key)
    return key


def create_app(test_config=None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    project_root = Path(app.root_path).parent
    instance_path = Path(app.instance_path)
    instance_path.mkdir(parents=True, exist_ok=True)
    production = os.environ.get("APP_ENV", "").strip().lower() == "production"

    app.config.from_mapping(
        SECRET_KEY=_secret_key(instance_path),
        DATABASE=str(instance_path / "app.db"),
        **default_paths(project_root / "data"),
        SQL_MAX_LENGTH=20_000,
        SQL_ROW_LIMIT=200,
        SQL_VALUE_MAX_BYTES=100_000,
        SQL_RESULT_MAX_BYTES=5_000_000,
        SQL_TIMEOUT_SECONDS=2.0,
        MAX_CONTENT_LENGTH=64 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=_environment_flag(
            "SESSION_COOKIE_SECURE", production
        ),
        PERMANENT_SESSION_LIFETIME=timedelta(days=180),
        FORCE_HTTPS=_environment_flag("FORCE_HTTPS", production),
        TRUST_PROXY_HEADERS=_environment_flag("TRUST_PROXY_HEADERS", False),
        TRUSTED_HOSTS=_trusted_hosts(),
        ADMIN_EMAILS=frozenset(
            item.strip().lower()
            for item in os.environ.get("ADMIN_EMAILS", "").split(",")
            if item.strip()
        ),
        FIRST_USER_ADMIN=_environment_flag("FIRST_USER_ADMIN", True),
        PUBLIC_BASE_URL=os.environ.get(
            "PUBLIC_BASE_URL", "https://belalevale.pythonanywhere.com"
        ).rstrip("/"),
        DEPLOY_WEBHOOK_SECRET=os.environ.get("DEPLOY_WEBHOOK_SECRET", "").strip(),
        DEPLOY_BRANCH=os.environ.get("DEPLOY_BRANCH", "main").strip() or "main",
        DEPLOY_WSGI_FILE=os.environ.get("DEPLOY_WSGI_FILE", "").strip(),
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["DEPLOY_WSGI_FILE"]:
        from .deploy import default_wsgi_file

        app.config["DEPLOY_WSGI_FILE"] = default_wsgi_file(app.config["PUBLIC_BASE_URL"])

    if app.config["TRUST_PROXY_HEADERS"]:
        app.wsgi_app = ProxyFix(
            app.wsgi_app,
            x_for=1,
            x_proto=1,
            x_host=1,
        )

    db.init_app(app)

    @app.before_request
    def enforce_https():
        if app.config["FORCE_HTTPS"] and not request.is_secure:
            return redirect(request.url.replace("http://", "https://", 1), code=308)
        return None

    @app.before_request
    def protect_session_and_forms():
        if request.endpoint == "deploy.github":
            return None  # webhook GitHub защищён подписью, а не CSRF и сессией
        session.permanent = True
        if "client_id" not in session:
            session["client_id"] = secrets.token_urlsafe(24)
        if "_csrf_token" not in session:
            session["_csrf_token"] = secrets.token_urlsafe(32)
        if request.method == "POST":
            expected = session["_csrf_token"]
            supplied = request.form.get("csrf_token", "")
            if not supplied or not hmac.compare_digest(
                expected.encode("utf-8"), supplied.encode("utf-8")
            ):
                abort(400, description="Недействительный CSRF-токен. Обновите страницу.")

    @app.after_request
    def add_security_headers(response):
        if app.config["FORCE_HTTPS"] and request.is_secure:
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'none'; style-src 'self'; "
            "img-src 'self' data:; object-src 'none'; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response

    @app.context_processor
    def template_helpers():
        from flask import g

        def player_summary():
            """Уровень и серия для шапки: считаются один раз за запрос."""
            if "player_summary" not in g:
                from .gamification import get_player, get_streak

                client_id = session.get("client_id")
                try:
                    g.player_summary = (
                        {**get_player(client_id), "streak": get_streak(client_id)}
                        if client_id else None
                    )
                except sqlite3.Error:
                    app.logger.exception("Не удалось посчитать опыт игрока")
                    g.player_summary = None
            return g.player_summary

        return {
            "player_summary": player_summary,
            "current_user": g.get("user"),
            "sql_log": lambda: g.get("sql_log", []),
            "sql_log_truncated": lambda: g.get("sql_log_truncated", False),
            "csrf_token": lambda: session["_csrf_token"],
            "chinook_available": Path(app.config["CHINOOK_DATABASE"]).is_file(),
            "dataset_available": lambda slug: Path(
                app.config[get_dataset(slug).config_key]
            ).is_file(),
            "public_base_url": app.config["PUBLIC_BASE_URL"],
        }

    from .admin import bp as admin_bp
    from .deploy import bp as deploy_bp
    from .auth import bp as auth_bp
    from .reports import bp as reports_bp
    from .routes import bp

    app.register_blueprint(bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(deploy_bp)

    @app.cli.command("set-role")
    @click.argument("email")
    @click.argument("role", type=click.Choice(["student", "admin"]))
    def set_role_command(email, role):
        """Назначить роль зарегистрированному пользователю по почте."""
        from .accounts import set_role_by_email

        if set_role_by_email(email.strip().lower(), role):
            click.echo(f"Пользователю {email} назначена роль {role}.")
        else:
            raise click.ClickException(f"Пользователь {email} не найден.")

    def error_page(error, status_code, title, message):
        return (
            render_template(
                "error.html",
                status_code=status_code,
                title=title,
                message=message,
                noindex=True,
            ),
            status_code,
        )

    @app.errorhandler(SecurityError)
    def untrusted_host(_error):
        # Host validation runs before Flask can build URLs for the error template.
        return "Недоверенный адрес сайта.", 400, {"Content-Type": "text/plain; charset=utf-8"}

    @app.errorhandler(400)
    def bad_request(error):
        return error_page(error, 400, "Некорректный запрос", error.description)

    @app.errorhandler(403)
    def forbidden(error):
        return error_page(
            error,
            403,
            "Недостаточно прав",
            "Эта страница доступна только администраторам.",
        )

    @app.errorhandler(404)
    def not_found(error):
        return error_page(
            error,
            404,
            "Страница не найдена",
            "Проверьте адрес или вернитесь к списку тем и заданий.",
        )

    @app.errorhandler(413)
    def payload_too_large(error):
        return error_page(
            error,
            413,
            "Слишком большой запрос",
            "Размер отправленных данных превышает допустимый предел.",
        )

    @app.errorhandler(sqlite3.Error)
    def service_database_error(error):
        app.logger.exception("Ошибка служебной базы данных", exc_info=error)
        return error_page(
            error,
            503,
            "Сервис временно недоступен",
            "Не удалось обратиться к служебной базе данных. Повторите действие позже.",
        )

    @app.errorhandler(500)
    def internal_error(error):
        return error_page(
            error,
            500,
            "Внутренняя ошибка",
            "Не удалось завершить действие. Попробуйте ещё раз.",
        )

    with app.app_context():
        db.init_app_db()
    return app
