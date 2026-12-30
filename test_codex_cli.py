import json
import os
import signal
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.app.agents.inventory_agent import InventoryAgent
from backend.app.agents.sales_agent import SalesAgent
from backend.app.services.llm_service import (
    LLMService,
    LLMUnavailableError,
)
from backend.app.services.response_formatter import ResponseFormatter


class FakeStdin:
    def __init__(self):
        self.content = b""
        self.closed = False

    def write(self, content):
        self.content += content

    def close(self):
        self.closed = True


class FakeProcess:
    next_pid = 2000

    def __init__(
        self,
        command,
        stdin,
        stdout,
        stderr,
        cwd,
        env,
        shell,
        start_new_session,
        payload=None,
        returncode=0,
        never_finishes=False,
    ):
        self.command = command
        self.stdin = FakeStdin()
        self.stderr = stderr
        self.cwd = Path(cwd)
        self.env = env
        self.shell = shell
        self.start_new_session = start_new_session
        self.returncode = None
        self.final_returncode = returncode
        self.never_finishes = never_finishes
        self.pid = self.next_pid
        FakeProcess.next_pid += 1

        if payload is not None:
            output_index = command.index("--output-last-message") + 1
            Path(command[output_index]).write_text(
                json.dumps(payload, ensure_ascii=False),
                encoding="utf-8",
            )

    def poll(self):
        if self.never_finishes:
            return None

        self.returncode = self.final_returncode
        return self.returncode

    def wait(self, timeout=None):
        self.returncode = -15
        return self.returncode


class ProcessFactory:
    def __init__(
        self,
        payload=None,
        returncode=0,
        never_finishes=False,
    ):
        self.payload = payload
        self.returncode = returncode
        self.never_finishes = never_finishes
        self.process = None

    def __call__(self, *args, **kwargs):
        self.process = FakeProcess(
            *args,
            **kwargs,
            payload=self.payload,
            returncode=self.returncode,
            never_finishes=self.never_finishes,
        )
        return self.process


class LLMServiceTests(unittest.TestCase):
    def setUp(self):
        self.fallback = {
            "type": "message",
            "data": {
                "title": "تحليل الطلبات",
                "category": "orders",
                "risk_level": "مرتفع",
                "summary": "قاعدة",
                "details": {"count": 2},
                "recommendations": ["قاعدة"],
            },
        }
        self.agent_result = {
            "selected_agent": "OrdersAgent",
            "result": {"delayed_count": 2},
        }
        self.payload = {
            "summary": "يوجد طلبان يحتاجان إلى المتابعة.",
            "orders_summary": "",
            "inventory_summary": "",
            "recommendations": ["تابع الطلبين المتأخرين."],
        }

    def test_enhances_only_prose_and_uses_safe_command(self):
        factory = ProcessFactory(payload=self.payload)
        enhanced = LLMService(
            codex_path="/safe/codex",
            process_factory=factory,
        ).enhance_response(
            "كم طلب متأخر؟",
            self.agent_result,
            self.fallback,
        )

        process = factory.process
        self.assertFalse(process.shell)
        self.assertTrue(process.start_new_session)
        self.assertEqual(process.command[-1], "-")
        self.assertIn("--ephemeral", process.command)
        self.assertIn("read-only", process.command)
        self.assertIn("--output-schema", process.command)
        self.assertNotIn("كم طلب متأخر؟", process.command)
        self.assertIn(
            "كم طلب متأخر؟",
            process.stdin.content.decode("utf-8"),
        )
        self.assertEqual(enhanced["data"]["category"], "orders")
        self.assertEqual(enhanced["data"]["risk_level"], "مرتفع")
        self.assertEqual(enhanced["data"]["details"], {"count": 2})
        self.assertEqual(self.fallback["data"]["summary"], "قاعدة")

    def test_prompt_contains_no_workbook_material(self):
        prompt = LLMService._build_prompt(
            "حلل الطلبات",
            self.agent_result,
        )

        self.assertNotIn(".xlsx", prompt)
        self.assertNotIn("workbook", prompt.lower())

    def test_workbook_paths_credentials_and_bytes_never_start_codex(self):
        unsafe_values = [
            {"workbook_path": "/tmp/store.xlsx"},
            {"credentials": {"access_token": "not-a-real-token"}},
            {"result": b"workbook-bytes"},
            {"result": "/Users/example/private/store.xls"},
        ]

        for unsafe_result in unsafe_values:
            with self.subTest(unsafe_result=unsafe_result):
                factory = ProcessFactory(payload=self.payload)
                service = LLMService(
                    codex_path="/safe/codex",
                    process_factory=factory,
                )

                with self.assertRaises(LLMUnavailableError):
                    service.enhance_response(
                        "حلل النتائج",
                        unsafe_result,
                        self.fallback,
                    )

                self.assertIsNone(factory.process)

    def test_sensitive_questions_never_start_codex(self):
        questions = [
            "حلل الملف /workspace/private/store.xlsx",
            r"حلل الملف C:\Users\example\store.xlsx",
            "حلل الطلبات password=example-password",
            "حلل الطلبات Bearer example-token",
            "حلل الطلبات sk-example12345678",
            "حلل الطلبات كلمة المرور: example-password",
            "س" * (LLMService.MAX_QUESTION_LENGTH + 1),
        ]

        for question in questions:
            with self.subTest(question=question):
                factory = ProcessFactory(payload=self.payload)
                service = LLMService(
                    codex_path="/safe/codex",
                    process_factory=factory,
                )

                with self.assertRaises(LLMUnavailableError):
                    service.enhance_response(
                        question,
                        self.agent_result,
                        self.fallback,
                    )

                self.assertIsNone(factory.process)

    def test_secrets_embedded_in_agent_text_never_start_codex(self):
        factory = ProcessFactory(payload=self.payload)
        service = LLMService(
            codex_path="/safe/codex",
            process_factory=factory,
        )

        with self.assertRaises(LLMUnavailableError):
            service.enhance_response(
                "حلل الطلبات",
                {"result": "authorization: Bearer example-token"},
                self.fallback,
            )

        self.assertIsNone(factory.process)

    def test_minimal_subprocess_environment_has_no_api_variables(self):
        with patch.dict(
            os.environ,
            {
                "PATH": "/usr/bin",
                "UNRELATED_SECRET": "must-not-pass-through",
            },
            clear=True,
        ):
            environment = LLMService._minimal_environment(
                Path("/tmp/isolated")
            )

        self.assertEqual(
            set(environment),
            {"HOME", "PATH", "TMPDIR", "LANG"},
        )

    def test_missing_cli_is_unavailable(self):
        with patch(
            "backend.app.services.llm_service.shutil.which",
            return_value=None,
        ), patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(LLMUnavailableError):
                LLMService()

    def test_nonzero_exit_is_unavailable(self):
        factory = ProcessFactory(
            payload=self.payload,
            returncode=1,
        )
        service = LLMService(
            codex_path="/safe/codex",
            process_factory=factory,
        )

        with self.assertRaises(LLMUnavailableError):
            service.enhance_response(
                "سؤال",
                self.agent_result,
                self.fallback,
            )

    def test_timeout_terminates_process_group(self):
        factory = ProcessFactory(
            never_finishes=True,
        )
        service = LLMService(
            codex_path="/safe/codex",
            timeout_seconds=0,
            process_factory=factory,
        )

        with patch(
            "backend.app.services.llm_service.os.killpg"
        ) as kill_group:
            with self.assertRaises(LLMUnavailableError):
                service.enhance_response(
                    "سؤال",
                    self.agent_result,
                    self.fallback,
                )

        kill_group.assert_called_with(
            factory.process.pid,
            signal.SIGTERM,
        )

    def test_malformed_output_is_unavailable(self):
        factory = ProcessFactory(payload={"summary": "ناقص"})
        service = LLMService(
            codex_path="/safe/codex",
            process_factory=factory,
        )

        with self.assertRaises(LLMUnavailableError):
            service.enhance_response(
                "سؤال",
                self.agent_result,
                self.fallback,
            )

    def test_invented_number_is_unavailable(self):
        payload = dict(self.payload)
        payload["summary"] = "يوجد 99 طلبًا متأخرًا."
        factory = ProcessFactory(payload=payload)
        service = LLMService(
            codex_path="/safe/codex",
            process_factory=factory,
        )

        with self.assertRaises(LLMUnavailableError):
            service.enhance_response(
                "سؤال",
                self.agent_result,
                self.fallback,
            )

    def test_formatted_arabic_numbers_preserve_calculated_facts(self):
        payload = dict(self.payload)
        payload["summary"] = "إجمالي المبيعات ١٬٢٥٠٫٥٠ ريال."
        agent_result = {
            "selected_agent": "SalesAgent",
            "result": {"total_sales": 1250.5},
        }
        factory = ProcessFactory(payload=payload)

        enhanced = LLMService(
            codex_path="/safe/codex",
            process_factory=factory,
        ).enhance_response("كم المبيعات؟", agent_result, self.fallback)

        self.assertIn("١٬٢٥٠٫٥٠", enhanced["data"]["summary"])

    def test_invented_arabic_number_is_unavailable(self):
        for summary in ("يوجد ٩٩ طلبًا متأخرًا.", "يوجد٩٩طلب متأخر."):
            with self.subTest(summary=summary):
                payload = dict(self.payload)
                payload["summary"] = summary
                service = LLMService(
                    codex_path="/safe/codex",
                    process_factory=ProcessFactory(payload=payload),
                )

                with self.assertRaises(LLMUnavailableError):
                    service.enhance_response(
                        "سؤال",
                        self.agent_result,
                        self.fallback,
                    )

    def test_oversized_output_is_unavailable(self):
        payload = dict(self.payload)
        payload["summary"] = "ع" * (
            LLMService.MAX_OUTPUT_BYTES + 1
        )
        factory = ProcessFactory(payload=payload)
        service = LLMService(
            codex_path="/safe/codex",
            process_factory=factory,
        )

        with self.assertRaises(LLMUnavailableError):
            service.enhance_response(
                "سؤال",
                self.agent_result,
                self.fallback,
            )


class EmptyDataTests(unittest.TestCase):
    def test_empty_sales_are_safe(self):
        result = SalesAgent([]).analyze_sales()

        self.assertEqual(result["total_sales"], 0)
        self.assertEqual(result["average_order_value"], 0)
        self.assertIsNone(result["highest_order"])

        formatted = ResponseFormatter().format(
            {"selected_agent": "SalesAgent", "result": result}
        )
        self.assertEqual(
            formatted["data"]["details"]["أعلى طلب"],
            "لا توجد بيانات",
        )

    def test_empty_inventory_is_safe(self):
        result = InventoryAgent([]).analyze_inventory()

        self.assertIsNone(result["best_selling_product"])
        self.assertEqual(result["low_stock_products"], [])

        formatted = ResponseFormatter().format(
            {"selected_agent": "InventoryAgent", "result": result}
        )
        self.assertEqual(
            formatted["data"]["details"]["المنتج الأكثر مبيعًا"],
            {},
        )


if __name__ == "__main__":
    unittest.main()
