from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import create_app


class DeploymentApplicationTests(unittest.TestCase):
    def test_local_development_keeps_the_existing_api_home(self):
        with TemporaryDirectory() as temporary_directory:
            missing_frontend = Path(temporary_directory) / "missing"
            client = TestClient(
                create_app(frontend_directory=missing_frontend)
            )

            response = client.get("/")

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["status"], "Running")

    def test_production_serves_the_built_arabic_frontend(self):
        with TemporaryDirectory() as temporary_directory:
            frontend = Path(temporary_directory)
            (frontend / "index.html").write_text(
                '<html lang="ar" dir="rtl">بصيرة</html>',
                encoding="utf-8",
            )
            client = TestClient(create_app(frontend_directory=frontend))

            response = client.get("/")

            self.assertEqual(response.status_code, 200)
            self.assertIn("بصيرة", response.text)
            self.assertIn("text/html", response.headers["content-type"])

    def test_production_keeps_api_health_checks_available(self):
        with TemporaryDirectory() as temporary_directory:
            frontend = Path(temporary_directory)
            (frontend / "index.html").write_text(
                "<html>Basira</html>", encoding="utf-8"
            )
            client = TestClient(create_app(frontend_directory=frontend))

            response = client.get("/healthz")

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["status"], "ok")

    def test_production_serves_built_javascript_assets(self):
        with TemporaryDirectory() as temporary_directory:
            frontend = Path(temporary_directory)
            assets = frontend / "assets"
            assets.mkdir()
            (frontend / "index.html").write_text(
                "<html>Basira</html>", encoding="utf-8"
            )
            (assets / "app.js").write_text(
                'console.log("basira")', encoding="utf-8"
            )
            client = TestClient(create_app(frontend_directory=frontend))

            response = client.get("/assets/app.js")

            self.assertEqual(response.status_code, 200)
            self.assertIn("basira", response.text)

    def test_configured_public_origins_are_explicitly_allowed(self):
        with TemporaryDirectory() as temporary_directory:
            with patch.dict(
                "os.environ",
                {"BASIRA_ALLOWED_ORIGINS": "https://basira.example.com"},
            ):
                client = TestClient(
                    create_app(frontend_directory=Path(temporary_directory))
                )

            response = client.options(
                "/upload/ask",
                headers={
                    "Origin": "https://basira.example.com",
                    "Access-Control-Request-Method": "POST",
                },
            )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(
                response.headers["access-control-allow-origin"],
                "https://basira.example.com",
            )

    def test_unknown_public_origins_are_not_permitted(self):
        with TemporaryDirectory() as temporary_directory:
            client = TestClient(
                create_app(frontend_directory=Path(temporary_directory))
            )

            response = client.options(
                "/upload/ask",
                headers={
                    "Origin": "https://unknown.example.com",
                    "Access-Control-Request-Method": "POST",
                },
            )

            self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
