import os
from html.parser import HTMLParser
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

from app import create_app
from app.db import get_app_db


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PUBLIC_ORIGIN = "https://belalevale.pythonanywhere.com"
TASK_URL = "/tasks/customers-brazil"


class HeadParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.canonicals = []
        self.icons = []
        self.in_head = False
        self.in_title = False
        self.unexpected_head_text = []

    def handle_starttag(self, tag, attrs):
        if tag == "head":
            self.in_head = True
        elif tag == "title":
            self.in_title = True
        attributes = dict(attrs)
        if tag == "meta" and ("name" in attributes or "property" in attributes):
            key = attributes.get("name") or attributes.get("property")
            self.meta.setdefault(key, []).append(attributes.get("content", ""))
        elif tag == "link" and "canonical" in attributes.get("rel", "").split():
            self.canonicals.append(attributes.get("href", ""))
        elif tag == "link" and "icon" in attributes.get("rel", "").split():
            self.icons.append(attributes)

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False
        elif tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_head and not self.in_title and data.strip():
            self.unexpected_head_text.append(data.strip())


class SeoTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.environment = mock.patch.dict(
            os.environ,
            {"SECRET_KEY": "test-secret-key-0123456789abcdef0123456789abcdef"},
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret-key-0123456789abcdef0123456789abcdef",
                "DATABASE": str(Path(self.temporary_directory.name) / "app.db"),
                "CHINOOK_DATABASE": str(PROJECT_ROOT / "data" / "chinook.db"),
            }
        )
        self.client = self.app.test_client()

    def parse(self, response):
        self.assertEqual(response.status_code, 200)
        parser = HeadParser()
        parser.feed(response.get_data(as_text=True))
        return parser

    def csrf_token(self):
        self.client.get(TASK_URL)
        with self.client.session_transaction() as session:
            return session["_csrf_token"]

    def test_icons_and_social_image_are_real_assets(self):
        with self.client.get("/favicon.ico") as favicon:
            self.assertEqual(favicon.status_code, 200)
            self.assertTrue(favicon.content_type.startswith("image/"))
            self.assertTrue(favicon.data.startswith(b"\x00\x00\x01\x00"))

        for path in (
            "/static/favicon.svg",
            "/static/favicon-192.png",
            "/static/favicon-512.png",
            "/static/apple-touch-icon.png",
            "/static/og-sql-trainer.png",
        ):
            with self.subTest(path=path), self.client.get(path) as response:
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.content_type.startswith("image/"))
                self.assertGreater(len(response.data), 500)

    def test_sitemap_lists_every_public_page_once(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content_type.startswith("application/xml"))
        root = ET.fromstring(response.data)
        namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locations = [node.text for node in root.findall("s:url/s:loc", namespace)]
        # главная, каталог, теория, консоль + по 2 страницы на базу (база, схема)
        # для трёх баз + 12 статей + 36 тем + 145 заданий
        self.assertEqual(len(locations), 203)
        self.assertEqual(len(set(locations)), 203)
        self.assertEqual(locations[0], f"{PUBLIC_ORIGIN}/")
        self.assertIn(f"{PUBLIC_ORIGIN}/schema", locations)
        self.assertIn(f"{PUBLIC_ORIGIN}/catalog", locations)
        self.assertNotIn(f"{PUBLIC_ORIGIN}/reports", locations)
        self.assertNotIn(f"{PUBLIC_ORIGIN}/admin/", locations)
        self.assertIn(f"{PUBLIC_ORIGIN}/topics/basics", locations)
        self.assertIn(f"{PUBLIC_ORIGIN}{TASK_URL}", locations)
        self.assertNotIn(f"{PUBLIC_ORIGIN}/attempts", locations)
        self.assertFalse(root.findall(".//s:lastmod", namespace))

        with self.app.app_context():
            database = get_app_db()
            database.execute(
                "UPDATE tasks SET is_active = 0 WHERE slug = 'customers-brazil'"
            )
            database.commit()
        updated = self.client.get("/sitemap.xml").get_data(as_text=True)
        self.assertNotIn(TASK_URL, updated)

    def test_robots_allows_crawling_and_references_sitemap(self):
        response = self.client.get("/robots.txt")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content_type.startswith("text/plain"))
        self.assertEqual(
            response.get_data(as_text=True),
            f"User-agent: *\nAllow: /\n\nSitemap: {PUBLIC_ORIGIN}/sitemap.xml\n",
        )

    def test_all_public_pages_have_unique_complete_metadata(self):
        sitemap = ET.fromstring(self.client.get("/sitemap.xml").data)
        namespace = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        urls = [node.text for node in sitemap.findall("s:url/s:loc", namespace)]
        descriptions = []
        for url in urls:
            path = urlparse(url).path
            with self.subTest(path=path):
                parser = self.parse(self.client.get(path))
                self.assertEqual(parser.unexpected_head_text, [])
                self.assertEqual(len(parser.meta["description"]), 1)
                description = parser.meta["description"][0]
                self.assertGreaterEqual(len(description), 50)
                self.assertLessEqual(len(description), 180)
                descriptions.append(description)
                self.assertEqual(parser.canonicals, [url])
                self.assertEqual(parser.meta["og:url"], [url])
                self.assertEqual(len(parser.meta["og:title"]), 1)
                self.assertEqual(parser.meta["og:description"], [description])
                self.assertEqual(parser.meta["og:type"], ["website"])
                self.assertEqual(parser.meta["twitter:card"], ["summary_large_image"])
                self.assertEqual(
                    parser.meta["og:image"],
                    [f"{PUBLIC_ORIGIN}/static/og-sql-trainer.png"],
                )
                self.assertEqual(
                    parser.meta["robots"],
                    ["index,follow,max-image-preview:large"],
                )
                self.assertGreaterEqual(len(parser.icons), 3)
        self.assertEqual(len(set(descriptions)), len(descriptions))

    def test_canonical_ignores_query_and_untrusted_request_origin(self):
        parser = self.parse(
            self.client.get(
                "/?utm_source=search", base_url="http://untrusted.example"
            )
        )
        self.assertEqual(parser.canonicals, [f"{PUBLIC_ORIGIN}/"])
        self.assertEqual(parser.meta["og:url"], [f"{PUBLIC_ORIGIN}/"])

    def test_history_errors_and_post_results_are_noindex(self):
        history = self.parse(self.client.get("/attempts"))
        self.assertEqual(history.meta["robots"], ["noindex,follow"])
        self.assertEqual(history.canonicals, [])

        missing = self.client.get("/does-not-exist")
        self.assertEqual(missing.status_code, 404)
        parser = HeadParser()
        parser.feed(missing.get_data(as_text=True))
        self.assertEqual(parser.meta["robots"], ["noindex,follow"])
        self.assertEqual(parser.canonicals, [])

        token = self.csrf_token()
        for action in ("run", "check"):
            with self.subTest(action=action):
                parser = self.parse(
                    self.client.post(
                        f"{TASK_URL}/{action}",
                        data={"sql": "SELECT 1", "csrf_token": token},
                    )
                )
                self.assertEqual(parser.meta["robots"], ["noindex,follow"])
                self.assertEqual(parser.canonicals, [f"{PUBLIC_ORIGIN}{TASK_URL}"])
                self.assertEqual(parser.meta["og:url"], [f"{PUBLIC_ORIGIN}{TASK_URL}"])


if __name__ == "__main__":
    unittest.main()
