import unittest

from web import app


class NotFoundTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_missing_page_links_back_to_the_application(self):
        response = self.client.get("/missing", environ_overrides={"SCRIPT_NAME": "/archive"})

        self.assertEqual(response.status_code, 404)
        self.assertIn(b"Page not found", response.data)
        self.assertIn(b'href="/archive/"', response.data)
        self.assertIn(b'href="/archive/search"', response.data)
        self.assertIn(b'href="/archive/static/css/main.css"', response.data)

    def test_missing_page_respects_head(self):
        response = self.client.head("/missing")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data, b"")

    def test_unsupported_method_is_still_a_405(self):
        self.assertEqual(self.client.post("/").status_code, 405)
