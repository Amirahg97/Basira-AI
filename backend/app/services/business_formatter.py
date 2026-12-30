import re
from difflib import SequenceMatcher


class BusinessFormatter:
    ARABIC_VARIANTS = str.maketrans(
        {"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"}
    )

    @staticmethod
    def number(value):
        number = float(value or 0)
        return f"{number:,.2f}".rstrip("0").rstrip(".")

    @classmethod
    def currency(cls, value):
        return f"{cls.number(value)} ريال"

    @classmethod
    def percentage(cls, value):
        return f"{cls.number(value)}%"

    @staticmethod
    def count(noun, count):
        count = int(count)
        forms = {
            "order": ("لا توجد طلبات", "طلب واحد", "طلبين", "طلبات"),
            "customer": (
                "لا يوجد عملاء",
                "عميل واحد",
                "عميلين",
                "عملاء",
            ),
            "city": ("لا توجد مدن", "مدينة واحدة", "مدينتين", "مدن"),
        }
        zero, one, two, plural = forms[noun]

        if count == 0:
            return zero
        if count == 1:
            return one
        if count == 2:
            return two
        return f"{count} {plural}"

    @classmethod
    def normalize_action(cls, text):
        value = str(text or "").strip().casefold()
        value = value.translate(cls.ARABIC_VARIANTS)
        value = re.sub(r"[،,؛;:.!?؟]+", " ", value)
        return re.sub(r"\s+", " ", value).strip()

    @classmethod
    def deduplicate(cls, actions, against=None):
        result = []
        normalized = [
            cls.normalize_action(value) for value in (against or [])
        ]

        for action in actions or []:
            if not isinstance(action, str) or not action.strip():
                continue
            candidate = cls.normalize_action(action)
            duplicate = any(
                candidate == existing
                or (
                    min(len(candidate), len(existing)) >= 30
                    and SequenceMatcher(
                        None, candidate, existing
                    ).ratio()
                    >= 0.9
                )
                for existing in normalized
            )
            if not duplicate:
                result.append(action.strip())
                normalized.append(candidate)

        return result
