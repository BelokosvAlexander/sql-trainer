"""Автообновление по webhook GitHub: подпись, фильтр событий и сам git pull."""

import hashlib
import hmac
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app.deploy import default_wsgi_file, run_deploy, signature_is_valid

from test_accounts_admin import AppTestCase

HOOK_SECRET = "test-webhook-secret"


def sign(body: bytes, secret: str = HOOK_SECRET) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


class WebhookRouteTests(AppTestCase):
    extra_config = {"DEPLOY_WEBHOOK_SECRET": HOOK_SECRET, "DEPLOY_WSGI_FILE": "/nonexistent_wsgi.py"}

    def hook(self, event, payload, signature=None):
        body = json.dumps(payload).encode()
        return self.client.post(
            "/deploy/github",
            data=body,
            headers={
                "X-GitHub-Event": event,
                "X-Hub-Signature-256": signature if signature is not None else sign(body),
                "Content-Type": "application/json",
            },
        )

    def test_ping_needs_valid_signature_but_no_csrf(self):
        response = self.hook("ping", {"zen": "ok"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("pong", response.get_data(as_text=True))
        self.assertEqual(self.hook("ping", {"zen": "ok"}, signature="sha256=00").status_code, 403)
        self.assertEqual(self.hook("ping", {"zen": "ok"}, signature="").status_code, 403)
        self.assertEqual(
            self.hook("ping", {"zen": "ok"}, signature=sign(b"{}", "wrong")).status_code, 403
        )

    def test_only_push_to_main_triggers_deploy(self):
        with mock.patch("app.deploy.run_deploy", return_value=(True, ["готово"])) as deploy, \
                mock.patch("app.deploy._write_log") as write_log:
            self.assertEqual(self.hook("issues", {}).status_code, 202)
            self.assertEqual(self.hook("push", {"ref": "refs/heads/feature"}).status_code, 202)
            deploy.assert_not_called()
            response = self.hook("push", {"ref": "refs/heads/main"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("готово", response.get_data(as_text=True))
        deploy.assert_called_once()
        self.assertEqual(deploy.call_args.args[:2], ("main", "/nonexistent_wsgi.py"))
        write_log.assert_called_once()

    def test_failed_deploy_returns_500(self):
        with mock.patch("app.deploy.run_deploy", return_value=(False, ["ошибка"])), \
                mock.patch("app.deploy._write_log"):
            self.assertEqual(self.hook("push", {"ref": "refs/heads/main"}).status_code, 500)

    def test_regular_forms_still_require_csrf(self):
        response = self.client.post("/login", data={"email": "a@b.c", "password": "x"})
        self.assertEqual(response.status_code, 400)


class WebhookDisabledTests(AppTestCase):
    extra_config = {"DEPLOY_WEBHOOK_SECRET": ""}

    def test_endpoint_hidden_without_secret(self):
        body = b"{}"
        response = self.client.post(
            "/deploy/github", data=body,
            headers={"X-GitHub-Event": "ping", "X-Hub-Signature-256": sign(body)},
        )
        self.assertEqual(response.status_code, 404)


class DeployHelpersTests(unittest.TestCase):
    def test_signature_and_wsgi_path_helpers(self):
        self.assertTrue(signature_is_valid("s", b"x", sign(b"x", "s")))
        self.assertFalse(signature_is_valid("", b"x", sign(b"x", "")))
        self.assertFalse(signature_is_valid("s", b"y", sign(b"x", "s")))
        self.assertEqual(
            default_wsgi_file("https://belalevale.pythonanywhere.com"),
            "/var/www/belalevale_pythonanywhere_com_wsgi.py",
        )

    def test_run_deploy_pulls_and_touches_wsgi(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                   "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}

            def git(*args, cwd):
                subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, env=env)

            origin, work, server = tmp / "origin.git", tmp / "work", tmp / "server"
            git("init", "--bare", "-b", "main", str(origin), cwd=tmp)
            git("clone", str(origin), str(work), cwd=tmp)
            (work / "a.txt").write_text("1")
            git("add", ".", cwd=work)
            git("commit", "-m", "one", cwd=work)
            git("push", "origin", "HEAD:main", cwd=work)
            git("clone", str(origin), str(server), cwd=tmp)

            wsgi = tmp / "site_wsgi.py"
            wsgi.write_text("# wsgi")
            os.utime(wsgi, (1_000_000, 1_000_000))

            ok, report = run_deploy("main", str(wsgi), tmp / "state", root=server)
            self.assertTrue(ok, report)
            self.assertIn("Новых коммитов нет", report[-1])
            self.assertEqual(wsgi.stat().st_mtime, 1_000_000)

            (work / "a.txt").write_text("2")
            git("commit", "-am", "two", cwd=work)
            git("push", "origin", "HEAD:main", cwd=work)
            ok, report = run_deploy("main", str(wsgi), tmp / "state", root=server)
            self.assertTrue(ok, report)
            self.assertEqual((server / "a.txt").read_text(), "2")
            self.assertGreater(wsgi.stat().st_mtime, 1_000_000)
            self.assertIn("сайт перезапускается", report[-1])

            # Локальная правка на сервере, конфликтующая с новым коммитом, не затирается.
            (server / "a.txt").write_text("local")
            (work / "a.txt").write_text("3")
            git("commit", "-am", "three", cwd=work)
            git("push", "origin", "HEAD:main", cwd=work)
            ok, report = run_deploy("main", str(wsgi), tmp / "state", root=server)
            self.assertFalse(ok)
            self.assertEqual((server / "a.txt").read_text(), "local")
