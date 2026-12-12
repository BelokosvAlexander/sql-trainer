import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from app import create_app


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHINOOK_DATABASE = PROJECT_ROOT / "data" / "chinook.db"
SECRET_KEY = "test-secret-key-0123456789abcdef0123456789abcdef"
HSTS_HEADER = "Strict-Transport-Security"
HSTS_VALUE = "max-age=31536000; includeSubDomains"


class ProductionTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.environment = mock.patch.dict(os.environ, {"SECRET_KEY": SECRET_KEY})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        for name in ("APP_ENV", "TRUSTED_HOSTS", "TRUST_PROXY_HEADERS"):
            os.environ.pop(name, None)

    def make_app(self, environment=None, test_config=None):
        if environment:
            environment_patch = mock.patch.dict(os.environ, environment)
            environment_patch.start()
            self.addCleanup(environment_patch.stop)

        config = {
            "TESTING": True,
            "SECRET_KEY": SECRET_KEY,
            "DATABASE": str(Path(self.temporary_directory.name) / "app.db"),
            "CHINOOK_DATABASE": str(CHINOOK_DATABASE),
        }
        if test_config:
            config.update(test_config)
        return create_app(config)

    def production_app(self, environment=None, test_config=None):
        production_environment = {"APP_ENV": "production"}
        if environment:
            production_environment.update(environment)
        return self.make_app(production_environment, test_config)

    def assert_secure_cookie(self, response):
        cookie = response.headers.get("Set-Cookie")
        self.assertIsNotNone(cookie)
        attributes = {part.strip().lower() for part in cookie.split(";")}
        self.assertIn("secure", attributes)

    def test_local_defaults_remain_unchanged(self):
        app = self.make_app()
        client = app.test_client()

        response = client.get("/", base_url="http://localhost/")

        self.assertFalse(app.config["SESSION_COOKIE_SECURE"])
        self.assertFalse(app.config["FORCE_HTTPS"])
        self.assertFalse(app.config["TRUST_PROXY_HEADERS"])
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(HSTS_HEADER, response.headers)
        cookie = response.headers.get("Set-Cookie")
        self.assertIsNotNone(cookie)
        attributes = {part.strip().lower() for part in cookie.split(";")}
        self.assertNotIn("secure", attributes)

    def test_production_https_get_sets_secure_cookie_and_hsts(self):
        app = self.production_app()
        client = app.test_client()

        response = client.get("/", base_url="https://localhost/")

        self.assertTrue(app.config["SESSION_COOKIE_SECURE"])
        self.assertTrue(app.config["FORCE_HTTPS"])
        self.assertEqual(response.status_code, 200)
        self.assert_secure_cookie(response)
        self.assertEqual(response.headers.get(HSTS_HEADER), HSTS_VALUE)

    def test_production_http_get_redirects_to_https_without_hsts(self):
        client = self.production_app().test_client()

        response = client.get("/", base_url="http://localhost/")

        self.assertEqual(response.status_code, 308)
        self.assertEqual(response.headers.get("Location"), "https://localhost/")
        self.assertNotIn(HSTS_HEADER, response.headers)

    def test_production_http_post_redirects_with_308(self):
        client = self.production_app().test_client()

        response = client.post("/", base_url="http://localhost/")

        self.assertEqual(response.status_code, 308)
        self.assertEqual(response.headers.get("Location"), "https://localhost/")
        self.assertNotIn(HSTS_HEADER, response.headers)

    def test_trusted_hosts_accepts_configured_host_and_rejects_another(self):
        app = self.production_app(
            environment={"TRUSTED_HOSTS": "localhost, example.com"}
        )
        client = app.test_client()

        accepted = client.get("/", base_url="https://localhost/")
        rejected = client.get("/", base_url="https://untrusted.test/")

        self.assertEqual(app.config["TRUSTED_HOSTS"], ["localhost", "example.com"])
        self.assertEqual(accepted.status_code, 200)
        self.assertEqual(rejected.status_code, 400)

    def test_proxy_headers_enable_forwarded_https(self):
        app = self.production_app(environment={"TRUST_PROXY_HEADERS": "true"})
        client = app.test_client()

        response = client.get(
            "/",
            base_url="http://localhost/",
            headers={"X-Forwarded-Proto": "https"},
        )

        self.assertTrue(app.config["TRUST_PROXY_HEADERS"])
        self.assertEqual(response.status_code, 200)
        self.assert_secure_cookie(response)
        self.assertEqual(response.headers.get(HSTS_HEADER), HSTS_VALUE)

    def test_forwarded_proto_is_ignored_without_proxy_header_trust(self):
        app = self.production_app()
        client = app.test_client()

        response = client.get(
            "/",
            base_url="http://localhost/",
            headers={"X-Forwarded-Proto": "https"},
        )

        self.assertFalse(app.config["TRUST_PROXY_HEADERS"])
        self.assertEqual(response.status_code, 308)
        self.assertEqual(response.headers.get("Location"), "https://localhost/")
        self.assertNotIn(HSTS_HEADER, response.headers)

    def test_test_config_can_disable_force_https(self):
        app = self.production_app(test_config={"FORCE_HTTPS": False})
        client = app.test_client()

        response = client.get("/", base_url="http://localhost/")

        self.assertFalse(app.config["FORCE_HTTPS"])
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(HSTS_HEADER, response.headers)


if __name__ == "__main__":
    unittest.main()
