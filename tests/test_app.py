import io
import os
import tempfile
import unittest

from app import create_app


class AjaiaDocsTestCase(unittest.TestCase):
    def setUp(self):
        fd, path = tempfile.mkstemp()
        os.close(fd)
        self.temp_db_path = path
        self.app = create_app(
            {
                "TESTING": True,
                "DATABASE": self.temp_db_path,
                "SECRET_KEY": "test-secret",
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        try:
            os.unlink(self.temp_db_path)
        except FileNotFoundError:
            pass

    def login_as(self, user_id):
        return self.client.post("/", data={"user_id": user_id}, follow_redirects=True)

    def test_document_creation_sharing_and_reopen(self):
        response = self.login_as(1)
        self.assertEqual(response.status_code, 200)

        create_response = self.client.post(
            "/documents/new",
            data={"title": "Roadmap"},
            follow_redirects=True,
        )
        self.assertIn(b"Roadmap", create_response.data)

        save_response = self.client.post(
            "/documents/1/save",
            data={
                "title": "Roadmap 2026",
                "content": "<h1>Plan</h1><p><strong>Ship faster</strong></p>",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Document saved", save_response.data)
        self.assertIn(b"Roadmap 2026", save_response.data)

        share_response = self.client.post(
            "/documents/1/share",
            data={"target_user_id": 2},
            follow_redirects=True,
        )
        self.assertIn(b"Shared with Nina", share_response.data)

        self.client.post("/logout", follow_redirects=True)
        self.login_as(2)
        dashboard = self.client.get("/dashboard")
        self.assertIn(b"Shared with you", dashboard.data)
        self.assertIn(b"Roadmap 2026", dashboard.data)

        open_response = self.client.get("/documents/1")
        self.assertIn(b"<h1>Plan</h1>", open_response.data)
        self.assertIn(b"Shared with you", open_response.data)

    def test_markdown_import_creates_document(self):
        self.login_as(1)
        response = self.client.post(
            "/documents/import",
            data={"file": (io.BytesIO(b"# Heading\n- one\n- two"), "notes.md")},
            content_type="multipart/form-data",
            follow_redirects=True,
        )
        self.assertIn(b"File imported as a new document", response.data)
        self.assertIn(b"Heading", response.data)
        self.assertIn(b"<ul>", response.data)


if __name__ == "__main__":
    unittest.main()
