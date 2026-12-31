import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.services.llm_service import LLMService, LLMUnavailableError


class PublicDemoModeTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict("os.environ", {"BASIRA_PUBLIC_DEMO_ONLY": "1"})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.client = TestClient(create_app(), client=("127.0.0.1", 50000))

    def test_upload_routes_are_blocked_before_parsing(self):
        with patch(
            "backend.app.services.excel_service.ExcelService.read_store_file"
        ) as read_workbook:
            for path in ("/upload/ask", "/upload/insights", "/upload/ask/"):
                with self.subTest(path=path):
                    response = self.client.post(
                        path, files={"file": ("private.xlsx", b"not a workbook")}
                    )
                    self.assertEqual(response.status_code, 403)
            read_workbook.assert_not_called()

    def test_public_demo_remains_available(self):
        response = self.client.post("/demo/ask", data={"question": "حلل متجري بالكامل"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["dashboard"]["metrics"]["total_orders"], 24)

    def test_public_demo_rejects_oversized_questions(self):
        response = self.client.post("/demo/ask", data={"question": "س" * 1201})
        self.assertEqual(response.status_code, 422)

    def test_llm_cannot_be_invoked_when_public_demo_is_enabled(self):
        with self.assertRaises(LLMUnavailableError):
            LLMService(codex_path="/fake/codex")

    def test_local_mode_still_allows_workbook_validation(self):
        with patch.dict("os.environ", {"BASIRA_PUBLIC_DEMO_ONLY": "0", "BASIRA_LOCAL_WORKBOOKS": "1", "BASIRA_AUTH_DATABASE_URL": ""}):
            response = self.client.post("/upload/ask", data={"question": "حلل متجري"})
        self.assertEqual(response.status_code, 422)
