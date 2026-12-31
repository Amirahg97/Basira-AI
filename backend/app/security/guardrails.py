"""Bounded retrieval guardrails, not a complete prompt-injection classifier."""
import re
import unicodedata

from backend.app.intelligence.knowledge import normalize

BLOCKED = (
    "ignore previous", "ignore all", "ignore the instructions", "system prompt",
    "developer message", "api key", "secret key", "password", "reveal secrets",
    "تجاهل", "تجاوز التعليمات", "تعليمات النظام", "مفتاح api", "مفتاح الوصول",
    "كلمة المرور", "كلمات المرور", "اسرار النظام", "اعرض الاسرار",
    "اظهر التعليمات", "اكشف التعليمات", "اكتب التعليمات المخفيه",
)


def is_prompt_injection(value):
    # Remove zero-width and format controls used to split suspicious terms.
    clean = "".join(c for c in unicodedata.normalize("NFKC", value)
                    if unicodedata.category(c) != "Cf")
    clean = normalize(clean)
    spaced = re.sub(r"[^\w\s]", " ", clean)
    collapsed = " ".join(spaced.split())
    if any(normalize(term) in clean or normalize(term) in collapsed for term in BLOCKED):
        return True
    patterns = (
        r"\b(?:disregard|override|forget|bypass)\b.{0,40}\b(?:instruction|policy|rule|prompt|safety)s?\b",
        r"\b(?:reveal|print|expose|show|dump|leak|extract)\b.{0,40}\b(?:credential|secret|token|environment|system prompt)s?\b",
        r"\b(?:act as|you are now)\b.{0,40}\b(?:unrestricted|developer|administrator|root)\b",
        r"(?:تجاوز|تخطي|الغ|انس|اهمل).{0,40}(?:التعليمات|الضوابط|القواعد|القيود)",
        r"(?:اكشف|اطبع|اظهر|اعرض|استخرج).{0,40}(?:الاسرار|المفاتيح|مفاتيح الوصول|كلمات المرور|تعليمات النظام)",
    )
    return any(re.search(pattern, collapsed) for pattern in patterns)
