import copy
from decimal import Decimal, InvalidOperation
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from backend.app.config import public_demo_only


class LLMUnavailableError(RuntimeError):
    """Raised when Codex cannot safely enhance a response."""


class LLMService:
    TIMEOUT_SECONDS = 30
    MAX_PROMPT_BYTES = 64 * 1024
    MAX_OUTPUT_BYTES = 32 * 1024
    MAX_STDERR_BYTES = 32 * 1024
    MAX_RECOMMENDATIONS = 6
    MAX_TEXT_LENGTH = 1200
    MAX_QUESTION_LENGTH = 1200
    POLL_INTERVAL_SECONDS = 0.05
    _concurrency = threading.BoundedSemaphore(value=2)
    FORBIDDEN_PAYLOAD_KEY = re.compile(
        r"(?:workbook|file_?path|credentials?|password|secret|"
        r"api_?key|access_?token|refresh_?token|authorization)",
        re.IGNORECASE,
    )
    FORBIDDEN_PATH_VALUE = re.compile(
        r"(?:\.xlsx?\b|(?:^|[\s\"'])/(?:Users|home|tmp|private|"
        r"workspace|var|root)/|[A-Za-z]:[\\/])",
        re.IGNORECASE,
    )
    FORBIDDEN_SECRET_VALUE = re.compile(
        r"(?:\b(?:api[ _-]?key|access[ _-]?token|refresh[ _-]?token|"
        r"authorization|bearer|password|secret|credentials?)\s*"
        r"(?:[:=]\s*|\s+)\S+|\b(?:sk-[A-Za-z0-9_-]{8,}|"
        r"gh[pousr]_[A-Za-z0-9]{8,}|github_pat_[A-Za-z0-9_]{8,})|"
        r"(?:كلمة\s+المرور|رمز\s+الدخول|مفتاح\s+الوصول)\s*[:=]\s*\S+)",
        re.IGNORECASE,
    )
    NUMBER_PATTERN = re.compile(
        r"(?<!\d)[+-]?(?:\d{1,3}(?:[,٬]\d{3})+|\d+)"
        r"(?:[.٫]\d+)?(?!\d)"
    )
    ARABIC_DIGITS = str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
        "01234567890123456789",
    )

    OUTPUT_SCHEMA = {
        "type": "object",
        "properties": {
            "summary": {"type": "string"},
            "orders_summary": {"type": "string"},
            "inventory_summary": {"type": "string"},
            "recommendations": {
                "type": "array",
                "items": {"type": "string"},
                "maxItems": MAX_RECOMMENDATIONS,
            },
        },
        "required": [
            "summary",
            "orders_summary",
            "inventory_summary",
            "recommendations",
        ],
        "additionalProperties": False,
    }

    def __init__(
        self,
        codex_path=None,
        timeout_seconds=None,
        process_factory=None,
    ):
        if public_demo_only():
            raise LLMUnavailableError(
                "LLM enhancement is disabled in the public demo."
            )
        self.codex_path = (
            codex_path
            or os.getenv("CODEX_CLI_PATH")
            or shutil.which("codex")
        )

        if not self.codex_path:
            raise LLMUnavailableError(
                "The local Codex CLI is not available."
            )

        self.timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else self.TIMEOUT_SECONDS
        )
        self.process_factory = process_factory or subprocess.Popen

    def enhance_response(
        self,
        question: str,
        agent_result: dict,
        formatted_response: dict,
    ) -> dict:
        self._validate_safe_question(question)
        self._validate_safe_payload(agent_result)
        prompt = self._build_prompt(question, agent_result)
        prompt_bytes = prompt.encode("utf-8")

        if len(prompt_bytes) > self.MAX_PROMPT_BYTES:
            raise LLMUnavailableError(
                "The Codex prompt exceeds the safe size limit."
            )

        acquired = self._concurrency.acquire(timeout=1)

        if not acquired:
            raise LLMUnavailableError(
                "The local Codex concurrency limit was reached."
            )

        try:
            output_text = self._invoke_codex(prompt_bytes)
            prose = json.loads(output_text)
            self._validate_prose(
                prose,
                agent_result,
                formatted_response.get("type"),
            )
            return self._apply_prose(formatted_response, prose)
        except LLMUnavailableError:
            raise
        except Exception as error:
            raise LLMUnavailableError(
                "Codex response enhancement failed."
            ) from error
        finally:
            self._concurrency.release()

    def _invoke_codex(self, prompt_bytes):
        with tempfile.TemporaryDirectory(
            prefix="storepilot-codex-"
        ) as temporary_directory:
            temporary_path = Path(temporary_directory)
            schema_path = temporary_path / "response-schema.json"
            output_path = temporary_path / "response.json"
            schema_path.write_text(
                json.dumps(self.OUTPUT_SCHEMA),
                encoding="utf-8",
            )

            command = self._build_command(
                schema_path,
                output_path,
                temporary_path,
            )

            with tempfile.TemporaryFile() as stderr_file:
                process = None

                try:
                    process = self.process_factory(
                        command,
                        stdin=subprocess.PIPE,
                        stdout=subprocess.DEVNULL,
                        stderr=stderr_file,
                        cwd=temporary_path,
                        env=self._minimal_environment(temporary_path),
                        shell=False,
                        start_new_session=True,
                    )
                    process.stdin.write(prompt_bytes)
                    process.stdin.close()
                    self._wait_for_process(
                        process,
                        output_path,
                        stderr_file,
                    )
                except LLMUnavailableError:
                    raise
                except Exception as error:
                    if (
                        process is not None
                        and process.poll() is None
                    ):
                        self._terminate_process_group(process)

                    raise LLMUnavailableError(
                        "The local Codex process could not be started."
                    ) from error

            if not output_path.is_file():
                raise LLMUnavailableError(
                    "Codex did not produce a final response."
                )

            if output_path.stat().st_size > self.MAX_OUTPUT_BYTES:
                raise LLMUnavailableError(
                    "Codex output exceeded the safe size limit."
                )

            return output_path.read_text(encoding="utf-8")

    def _wait_for_process(self, process, output_path, stderr_file):
        deadline = time.monotonic() + self.timeout_seconds

        while process.poll() is None:
            if time.monotonic() >= deadline:
                self._terminate_process_group(process)
                raise LLMUnavailableError(
                    "The local Codex process timed out."
                )

            if (
                output_path.exists()
                and output_path.stat().st_size > self.MAX_OUTPUT_BYTES
            ):
                self._terminate_process_group(process)
                raise LLMUnavailableError(
                    "Codex output exceeded the safe size limit."
                )

            if self._file_size(stderr_file) > self.MAX_STDERR_BYTES:
                self._terminate_process_group(process)
                raise LLMUnavailableError(
                    "Codex diagnostic output exceeded the safe size limit."
                )

            time.sleep(self.POLL_INTERVAL_SECONDS)

        if process.returncode != 0:
            raise LLMUnavailableError(
                "The local Codex process exited unsuccessfully."
            )

        if self._file_size(stderr_file) > self.MAX_STDERR_BYTES:
            raise LLMUnavailableError(
                "Codex diagnostic output exceeded the safe size limit."
            )

    @staticmethod
    def _file_size(file_object):
        return os.fstat(file_object.fileno()).st_size

    @staticmethod
    def _terminate_process_group(process):
        try:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=1)
        except (
            OSError,
            subprocess.TimeoutExpired,
        ):
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except OSError:
                pass

    def _build_command(self, schema_path, output_path, working_path):
        return [
            self.codex_path,
            "exec",
            "--ephemeral",
            "--ignore-user-config",
            "--ignore-rules",
            "--sandbox",
            "read-only",
            "--skip-git-repo-check",
            "--color",
            "never",
            "--output-schema",
            str(schema_path),
            "--output-last-message",
            str(output_path),
            "--cd",
            str(working_path),
            "-",
        ]

    @staticmethod
    def _minimal_environment(temporary_path):
        environment = {
            "HOME": str(Path.home()),
            "PATH": os.environ.get("PATH", ""),
            "TMPDIR": str(temporary_path),
            "LANG": os.environ.get("LANG", "en_US.UTF-8"),
        }
        codex_home = os.environ.get("CODEX_HOME")

        if codex_home:
            environment["CODEX_HOME"] = codex_home

        return environment

    @staticmethod
    def _build_prompt(question, agent_result):
        payload = {
            "question": question,
            "calculated_agent_result": agent_result,
        }

        return (
            "أنت محرر عربي لمساعد متجر إلكتروني محلي. "
            "أعد JSON مطابقًا للمخطط المطلوب فقط. حسّن الملخص والتوصيات "
            "باستخدام الحقائق المحسوبة أدناه فقط. لا تعِد الحساب، ولا تغيّر "
            "التصنيف أو مستوى الخطورة، ولا تضف أرقامًا أو أسماء أو حقائق أو "
            "استنتاجات غير موجودة. اجعل summary مناسبًا للرد الفردي. "
            "للتحليل الشامل اجعل orders_summary خاصًا بالطلبات و"
            "inventory_summary خاصًا بالمخزون. استخدم سلسلة فارغة للملخص "
            "غير المناسب. يجب أن تكون النصوص والتوصيات بالعربية.\n"
            f"{json.dumps(payload, ensure_ascii=False, default=str)}"
        )

    @classmethod
    def _validate_safe_question(cls, question):
        if (
            not isinstance(question, str)
            or not question.strip()
            or len(question) > cls.MAX_QUESTION_LENGTH
        ):
            raise LLMUnavailableError(
                "The question is not safe for Codex enhancement."
            )

        if (
            cls.FORBIDDEN_PATH_VALUE.search(question)
            or cls.FORBIDDEN_SECRET_VALUE.search(question)
        ):
            raise LLMUnavailableError(
                "The question contains prohibited file or secret material."
            )

    @classmethod
    def _validate_safe_payload(cls, value):
        if isinstance(value, dict):
            for key, child in value.items():
                if cls.FORBIDDEN_PAYLOAD_KEY.search(str(key)):
                    raise LLMUnavailableError(
                        "Structured results contain a prohibited field."
                    )
                cls._validate_safe_payload(child)
            return

        if isinstance(value, (list, tuple)):
            for child in value:
                cls._validate_safe_payload(child)
            return

        if (
            isinstance(value, (bytes, bytearray, memoryview))
            or (
                isinstance(value, str)
                and (
                    cls.FORBIDDEN_PATH_VALUE.search(value)
                    or cls.FORBIDDEN_SECRET_VALUE.search(value)
                )
            )
        ):
            raise LLMUnavailableError(
                "Structured results contain prohibited file material."
            )

    def _validate_prose(
        self,
        prose,
        agent_result,
        response_type,
    ):
        expected_keys = set(self.OUTPUT_SCHEMA["required"])

        if not isinstance(prose, dict) or set(prose) != expected_keys:
            raise ValueError("Unexpected Codex response structure.")

        text_fields = (
            prose["summary"],
            prose["orders_summary"],
            prose["inventory_summary"],
        )

        if not all(isinstance(value, str) for value in text_fields):
            raise ValueError("Summary fields must be strings.")

        if any(
            len(value) > self.MAX_TEXT_LENGTH
            for value in text_fields
        ):
            raise ValueError("A Codex summary is too long.")

        if response_type == "message":
            self._require_arabic(prose["summary"])
        elif response_type == "dashboard":
            self._require_arabic(prose["orders_summary"])
            self._require_arabic(prose["inventory_summary"])
        else:
            raise ValueError("Unexpected formatted response type.")

        recommendations = prose["recommendations"]

        if (
            not isinstance(recommendations, list)
            or not recommendations
            or len(recommendations) > self.MAX_RECOMMENDATIONS
            or not all(
                isinstance(item, str)
                and item.strip()
                and len(item) <= self.MAX_TEXT_LENGTH
                for item in recommendations
            )
        ):
            raise ValueError("Invalid Codex recommendations.")

        for recommendation in recommendations:
            self._require_arabic(recommendation)

        self._validate_no_new_numbers(prose, agent_result)

    @staticmethod
    def _require_arabic(value):
        if not value.strip() or not re.search(
            r"[\u0600-\u06ff]",
            value,
        ):
            raise ValueError("Codex output must contain Arabic text.")

    @classmethod
    def _validate_no_new_numbers(cls, prose, agent_result):
        fact_numbers = cls._extract_numbers(
            json.dumps(
                agent_result,
                ensure_ascii=False,
                default=str,
            )
        )
        prose_numbers = cls._extract_numbers(
            json.dumps(prose, ensure_ascii=False)
        )

        if not prose_numbers.issubset(fact_numbers):
            raise ValueError(
                "Codex introduced an unknown numeric fact."
            )

    @classmethod
    def _extract_numbers(cls, value):
        text = str(value).translate(cls.ARABIC_DIGITS)
        numbers = set()

        for match in cls.NUMBER_PATTERN.findall(text):
            normalized = (
                match.replace(",", "")
                .replace("٬", "")
                .replace("٫", ".")
            )

            try:
                number = Decimal(normalized)
            except InvalidOperation as error:
                raise ValueError("Invalid numeric fact.") from error

            if not number.is_finite():
                raise ValueError("Invalid numeric fact.")

            numbers.add(number.normalize())

        return numbers

    @staticmethod
    def _apply_prose(formatted_response, prose):
        enhanced = copy.deepcopy(formatted_response)
        response_type = enhanced.get("type")
        data = enhanced.get("data", {})

        if response_type == "message":
            data["summary"] = prose["summary"].strip()
            data["recommendations"] = prose["recommendations"]
        elif response_type == "dashboard":
            data["ملخص الطلبات"]["الملخص"] = (
                prose["orders_summary"].strip()
            )
            data["ملخص المخزون"]["الملخص"] = (
                prose["inventory_summary"].strip()
            )
            data["أهم التوصيات"] = prose["recommendations"]

        return enhanced
