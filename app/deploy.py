"""Автообновление сайта по webhook от GitHub.

GitHub после каждого push присылает POST на /deploy/github, подписанный
общим секретом (заголовок X-Hub-Signature-256). Если подпись верна и
обновилась отслеживаемая ветка, сервер делает ``git pull --ff-only``,
при изменении requirements.txt доустанавливает зависимости и обновляет
дату WSGI-файла — на PythonAnywhere это то же самое, что кнопка Reload.

Без переменной окружения DEPLOY_WEBHOOK_SECRET адрес не существует (404).
"""

from __future__ import annotations

import fcntl
import hashlib
import hmac
import os
import subprocess
import sys
import time
from pathlib import Path

from flask import Blueprint, abort, current_app, request


bp = Blueprint("deploy", __name__)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAX_PAYLOAD_BYTES = 5 * 1024 * 1024
GIT_TIMEOUT_SECONDS = 60
PIP_TIMEOUT_SECONDS = 300


def default_wsgi_file(public_base_url: str) -> str:
    """WSGI-файл PythonAnywhere: /var/www/<домен с _ вместо .>_wsgi.py."""
    host = public_base_url.split("://", 1)[-1].split("/", 1)[0].lower()
    return f"/var/www/{host.replace('.', '_').replace('-', '_')}_wsgi.py"


def signature_is_valid(secret: str, body: bytes, header: str) -> bool:
    if not secret or not header.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header.removeprefix("sha256="))


def _run(command: list[str], timeout: int, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _head(root: Path) -> str:
    return _run(["git", "rev-parse", "HEAD"], GIT_TIMEOUT_SECONDS, root).stdout.strip()


def _write_log(state_dir: Path, lines: list[str]) -> None:
    state_dir.mkdir(parents=True, exist_ok=True)
    log_file = state_dir / "deploy.log"
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with log_file.open("a", encoding="utf-8") as handle:
        handle.write(f"[{stamp}]\n" + "\n".join(lines) + "\n\n")


def run_deploy(
    branch: str, wsgi_file: str, state_dir: Path, root: Path = PROJECT_ROOT
) -> tuple[bool, list[str]]:
    """git pull → (pip install) → touch WSGI. Возвращает успех и журнал."""
    report: list[str] = []
    state_dir.mkdir(parents=True, exist_ok=True)
    with (state_dir / "deploy.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # два push подряд не обновляют одновременно
        before = _head(root)
        pull = _run(["git", "pull", "--ff-only", "origin", branch], GIT_TIMEOUT_SECONDS, root)
        report.append(f"$ git pull --ff-only origin {branch}")
        report.append((pull.stdout + pull.stderr).strip())
        if pull.returncode != 0:
            report.append("Обновление остановлено: git pull завершился с ошибкой.")
            return False, report

        after = _head(root)
        if before == after:
            report.append("Новых коммитов нет, перезапуск не нужен.")
            return True, report

        changed = _run(
            ["git", "diff", "--name-only", before, after], GIT_TIMEOUT_SECONDS, root
        ).stdout.split()
        if "requirements.txt" in changed:
            pip = _run(
                [sys.executable, "-m", "pip", "install", "-q", "-r", "requirements.txt"],
                PIP_TIMEOUT_SECONDS,
                root,
            )
            report.append("$ pip install -r requirements.txt")
            report.append((pip.stdout + pip.stderr).strip() or "ok")
            if pip.returncode != 0:
                report.append("Обновление остановлено: не удалось установить зависимости.")
                return False, report

        wsgi_path = Path(wsgi_file)
        if not wsgi_path.is_file():
            report.append(f"Код обновлён до {after[:7]}, но WSGI-файл {wsgi_file} не найден: нажмите Reload вручную.")
            return False, report
        wsgi_path.touch()
        report.append(f"Код обновлён {before[:7]} → {after[:7]}; сайт перезапускается.")
        return True, report


@bp.post("/deploy/github")
def github():
    secret = current_app.config.get("DEPLOY_WEBHOOK_SECRET", "")
    if not secret:
        abort(404)

    request.max_content_length = MAX_PAYLOAD_BYTES
    body = request.get_data(cache=True)
    if not signature_is_valid(secret, body, request.headers.get("X-Hub-Signature-256", "")):
        return "Неверная подпись.\n", 403, {"Content-Type": "text/plain; charset=utf-8"}

    text = {"Content-Type": "text/plain; charset=utf-8"}
    event = request.headers.get("X-GitHub-Event", "")
    if event == "ping":
        return "pong: webhook настроен верно.\n", 200, text
    if event != "push":
        return f"Событие {event or '?'} пропущено.\n", 202, text

    payload = request.get_json(silent=True) or {}
    branch = current_app.config["DEPLOY_BRANCH"]
    if payload.get("ref") != f"refs/heads/{branch}":
        return f"Push не в ветку {branch}, пропущено.\n", 202, text

    state_dir = Path(current_app.instance_path)
    ok, report = run_deploy(branch, current_app.config["DEPLOY_WSGI_FILE"], state_dir)
    _write_log(state_dir, report)
    return "\n".join(report) + "\n", (200 if ok else 500), text
