from difflib import SequenceMatcher
from io import BytesIO
from math import isfinite
import re
import unicodedata
from zipfile import BadZipFile, ZipFile

import pandas as pd
from fastapi import HTTPException, UploadFile


class ExcelService:
    FUZZY_THRESHOLD = 0.86
    MAX_UPLOAD_BYTES = 10 * 1024 * 1024
    READ_CHUNK_BYTES = 1024 * 1024
    MAX_WORKBOOK_SHEETS = 20
    MAX_ROWS_PER_SHEET = 50000
    MAX_COLUMNS_PER_SHEET = 256
    MAX_ARCHIVE_MEMBERS = 200
    MAX_UNCOMPRESSED_BYTES = 64 * 1024 * 1024

    ORDER_ALIASES = {
        "order_id": [
            "order_id",
            "order id",
            "order number",
            "رقم الطلب",
        ],
        "customer": [
            "customer",
            "customer name",
            "client",
            "client name",
            "buyer",
            "العميل",
            "اسم العميل",
        ],
        "status": [
            "status",
            "order status",
            "الحالة",
            "حالة الطلب",
        ],
        "sales": [
            "sales",
            "total",
            "amount",
            "revenue",
            "order value",
            "قيمة الطلب",
            "المبيعات",
            "الإجمالي",
        ],
        "city": [
            "city",
            "location",
            "المدينة",
        ],
        "date": [
            "date",
            "order date",
            "created at",
            "التاريخ",
            "تاريخ الطلب",
        ],
    }
    PRODUCT_ALIASES = {
        "id": [
            "id",
            "product id",
            "sku",
            "رقم المنتج",
            "رمز المنتج",
        ],
        "name": [
            "name",
            "product",
            "product name",
            "item",
            "item name",
            "المنتج",
            "اسم المنتج",
        ],
        "stock": [
            "stock",
            "inventory",
            "stock quantity",
            "quantity in stock",
            "available quantity",
            "المخزون",
            "كمية المخزون",
            "الكمية المتاحة",
        ],
        "sold": [
            "sold",
            "units sold",
            "quantity sold",
            "sales quantity",
            "المباع",
            "الكمية المباعة",
            "الوحدات المباعة",
        ],
    }
    REQUIRED_ORDER_COLUMNS = {
        "order_id",
        "customer",
        "status",
        "sales",
    }
    ORDER_OUTPUT_COLUMNS = [
        "order_id",
        "customer",
        "status",
        "sales",
        "city",
        "date",
    ]
    ORDER_DISPLAY_NAMES = {
        "order_id": "رقم الطلب",
        "customer": "اسم العميل",
        "status": "حالة الطلب",
        "sales": "قيمة الطلب",
    }
    REQUIRED_PRODUCT_COLUMNS = {"name", "stock", "sold"}
    ORDER_SHEET_HINTS = {
        "orders",
        "order",
        "sales",
        "طلبات",
        "الطلبات",
        "مبيعات",
    }
    PRODUCT_SHEET_HINTS = {
        "products",
        "product",
        "inventory",
        "stock",
        "منتجات",
        "المنتجات",
        "مخزون",
    }
    STATUS_ALIASES = {
        "delayed": "Delayed",
        "late": "Delayed",
        "متاخر": "Delayed",
        "متأخر": "Delayed",
        "متاخرة": "Delayed",
        "متأخرة": "Delayed",
        "shipped": "Shipped",
        "dispatched": "Shipped",
        "تم الشحن": "Shipped",
        "مشحون": "Shipped",
        "pending": "Pending",
        "قيد الانتظار": "Pending",
        "processing": "Processing",
        "قيد المعالجة": "Processing",
        "delivered": "Delivered",
        "تم التوصيل": "Delivered",
        "completed": "Completed",
        "مكتمل": "Completed",
        "cancelled": "Cancelled",
        "canceled": "Cancelled",
        "ملغي": "Cancelled",
        "ملغى": "Cancelled",
        "refunded": "Refunded",
        "مسترجع": "Refunded",
        "returned": "Returned",
        "مرتجع": "Returned",
        "failed": "Failed",
        "فاشل": "Failed",
    }

    @staticmethod
    async def read_store_file(file: UploadFile) -> dict:
        try:
            if not file.filename:
                raise HTTPException(
                    status_code=400,
                    detail="لم يتم اختيار ملف.",
                )

            if not file.filename.lower().endswith((".xlsx", ".xls")):
                raise HTTPException(
                    status_code=400,
                    detail="يرجى رفع ملف Excel بصيغة xlsx أو xls.",
                )

            file_content = await ExcelService._read_limited_content(file)

            if not file_content:
                raise HTTPException(
                    status_code=400,
                    detail="ملف Excel فارغ.",
                )

            ExcelService._validate_workbook_archive(
                file.filename,
                file_content,
            )
            workbook = pd.ExcelFile(BytesIO(file_content))

            if len(workbook.sheet_names) > ExcelService.MAX_WORKBOOK_SHEETS:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "يتجاوز ملف Excel الحد المسموح لعدد الأوراق "
                        f"({ExcelService.MAX_WORKBOOK_SHEETS})."
                    ),
                )

            dataframes = {}

            for sheet_name in workbook.sheet_names:
                headers = pd.read_excel(
                    workbook,
                    sheet_name=sheet_name,
                    nrows=0,
                )

                if len(headers.columns) > ExcelService.MAX_COLUMNS_PER_SHEET:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"تحتوي ورقة {sheet_name} على عدد أعمدة "
                            "يتجاوز الحد المسموح."
                        ),
                    )

                dataframe = pd.read_excel(
                    workbook,
                    sheet_name=sheet_name,
                    nrows=ExcelService.MAX_ROWS_PER_SHEET + 1,
                )

                if len(dataframe) > ExcelService.MAX_ROWS_PER_SHEET:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"تتجاوز ورقة {sheet_name} الحد المسموح "
                            f"({ExcelService.MAX_ROWS_PER_SHEET} صف)."
                        ),
                    )

                dataframes[sheet_name] = dataframe

            if not dataframes:
                raise HTTPException(
                    status_code=400,
                    detail="ملف Excel لا يحتوي على أوراق قابلة للقراءة.",
                )

            order_sheet, order_mapping = (
                ExcelService._select_order_sheet(dataframes)
            )
            orders = ExcelService._normalize_orders(
                dataframes[order_sheet],
                order_mapping,
                order_sheet,
            )

            product_selection = ExcelService._select_product_sheet(
                dataframes,
                excluded_sheet=order_sheet,
            )
            products = []

            if product_selection is not None:
                product_sheet, product_mapping = product_selection
                products = ExcelService._normalize_products(
                    dataframes[product_sheet],
                    product_mapping,
                    product_sheet,
                )

            return {
                "orders": orders,
                "products": products,
            }

        except HTTPException:
            raise
        except Exception as error:
            raise HTTPException(
                status_code=400,
                detail=(
                    "تعذر قراءة ملف Excel. تأكدي من سلامة الملف "
                    "واستخدام صيغة مدعومة."
                ),
            ) from error
        finally:
            await file.close()

    @staticmethod
    async def _read_limited_content(file):
        chunks = []
        total_bytes = 0

        while True:
            chunk = await file.read(ExcelService.READ_CHUNK_BYTES)

            if not chunk:
                break

            total_bytes += len(chunk)

            if total_bytes > ExcelService.MAX_UPLOAD_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail=(
                        "يتجاوز حجم ملف Excel الحد المسموح "
                        "(10 ميجابايت)."
                    ),
                )

            chunks.append(chunk)

        return b"".join(chunks)

    @staticmethod
    def _validate_workbook_archive(filename, content):
        if not filename.lower().endswith(".xlsx"):
            return

        try:
            with ZipFile(BytesIO(content)) as archive:
                members = archive.infolist()

                if len(members) > ExcelService.MAX_ARCHIVE_MEMBERS:
                    raise HTTPException(
                        status_code=400,
                        detail="يحتوي ملف Excel على بنية غير آمنة.",
                    )

                total_uncompressed_bytes = sum(
                    member.file_size for member in members
                )

                if (
                    total_uncompressed_bytes
                    > ExcelService.MAX_UNCOMPRESSED_BYTES
                ):
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            "يتجاوز محتوى ملف Excel بعد فك الضغط "
                            "الحد المسموح."
                        ),
                    )
        except BadZipFile as error:
            raise HTTPException(
                status_code=400,
                detail="ملف Excel تالف أو لا يطابق صيغة xlsx.",
            ) from error

    @staticmethod
    def to_agent_orders(normalized_orders):
        return [
            {
                "id": order["order_id"],
                "customer": order["customer"],
                "status": order["status"],
                "total": order["sales"],
                "city": order.get("city", ""),
                "date": order.get("date", ""),
            }
            for order in normalized_orders
        ]

    @staticmethod
    def _select_order_sheet(dataframes):
        candidates = []

        for sheet_name, dataframe in dataframes.items():
            mapping = ExcelService._match_columns(
                dataframe.columns,
                ExcelService.ORDER_ALIASES,
            )
            matched_required = len(
                ExcelService.REQUIRED_ORDER_COLUMNS
                & set(mapping)
            )
            hint = (
                ExcelService._normalize_label(sheet_name)
                in ExcelService.ORDER_SHEET_HINTS
            )
            candidates.append(
                (
                    matched_required,
                    int(hint),
                    sheet_name,
                    mapping,
                )
            )

        _, _, sheet_name, mapping = max(
            candidates,
            key=lambda item: (item[0], item[1]),
        )
        missing = (
            ExcelService.REQUIRED_ORDER_COLUMNS - set(mapping)
        )

        if missing:
            raise HTTPException(
                status_code=400,
                detail=ExcelService._missing_order_columns_message(
                    missing,
                ),
            )

        return sheet_name, mapping

    @staticmethod
    def _select_product_sheet(dataframes, excluded_sheet):
        candidates = []

        for sheet_name, dataframe in dataframes.items():
            if sheet_name == excluded_sheet:
                continue

            mapping = ExcelService._match_columns(
                dataframe.columns,
                ExcelService.PRODUCT_ALIASES,
            )
            matched_required = len(
                ExcelService.REQUIRED_PRODUCT_COLUMNS
                & set(mapping)
            )
            hint = (
                ExcelService._normalize_label(sheet_name)
                in ExcelService.PRODUCT_SHEET_HINTS
            )
            candidates.append(
                (
                    matched_required,
                    int(hint),
                    sheet_name,
                    mapping,
                )
            )

        if not candidates:
            return None

        matched_count, hinted, sheet_name, mapping = max(
            candidates,
            key=lambda item: (item[0], item[1]),
        )

        if matched_count < 2 and not hinted:
            return None

        missing = (
            ExcelService.REQUIRED_PRODUCT_COLUMNS - set(mapping)
        )

        if missing:
            raise HTTPException(
                status_code=400,
                detail=ExcelService._missing_columns_message(
                    "المنتجات",
                    missing,
                    ExcelService.PRODUCT_ALIASES,
                    sheet_name,
                ),
            )

        return sheet_name, mapping

    @staticmethod
    def _match_columns(columns, aliases):
        candidates = []

        for source_column in columns:
            source_normalized = ExcelService._normalize_label(
                source_column
            )

            for canonical, canonical_aliases in aliases.items():
                score = max(
                    ExcelService._alias_score(
                        source_normalized,
                        ExcelService._normalize_label(alias),
                    )
                    for alias in canonical_aliases
                )

                if score >= ExcelService.FUZZY_THRESHOLD:
                    candidates.append(
                        (score, canonical, source_column)
                    )

        mapping = {}
        used_sources = set()

        for _, canonical, source_column in sorted(
            candidates,
            reverse=True,
        ):
            if (
                canonical not in mapping
                and source_column not in used_sources
            ):
                mapping[canonical] = source_column
                used_sources.add(source_column)

        return mapping

    @staticmethod
    def _alias_score(source, alias):
        if source == alias:
            return 1.0

        if len(alias) >= 4 and alias in source:
            return 0.96

        if len(source) >= 4 and source in alias:
            return 0.92

        return SequenceMatcher(None, source, alias).ratio()

    @staticmethod
    def _normalize_label(value):
        normalized = unicodedata.normalize(
            "NFKD",
            str(value).strip().casefold(),
        )
        normalized = "".join(
            character
            for character in normalized
            if not unicodedata.combining(character)
        )
        normalized = (
            normalized
            .replace("أ", "ا")
            .replace("إ", "ا")
            .replace("آ", "ا")
        )

        return re.sub(r"[^0-9a-z\u0600-\u06ff]+", " ", normalized).strip()

    @staticmethod
    def _normalize_orders(dataframe, mapping, sheet_name):
        normalized = ExcelService._select_and_rename(
            dataframe,
            mapping,
        )
        normalized = ExcelService._remove_empty_rows(normalized)

        if normalized.empty:
            raise HTTPException(
                status_code=400,
                detail="تعذر تحليل الملف. ملف Excel لا يحتوي على بيانات.",
            )

        ExcelService._validate_required_values(
            normalized,
            {"order_id"},
            "الطلبات",
        )
        ExcelService._validate_text_columns(
            normalized,
            {"customer", "status"},
            "الطلبات",
        )
        ExcelService._validate_numeric_columns(
            normalized,
            {"sales"},
            "الطلبات",
        )
        normalized["status"] = normalized["status"].map(
            ExcelService._normalize_status
        )

        for optional_column in ("city", "date"):
            if optional_column not in normalized:
                normalized[optional_column] = ""

        normalized["city"] = normalized["city"].map(
            ExcelService._normalize_optional_text
        )
        normalized["date"] = normalized["date"].map(
            ExcelService._normalize_date
        )
        normalized["order_id"] = normalized["order_id"].map(
            ExcelService._normalize_identifier
        )

        return normalized[
            ExcelService.ORDER_OUTPUT_COLUMNS
        ].fillna("").to_dict(orient="records")

    @staticmethod
    def _normalize_products(dataframe, mapping, sheet_name):
        normalized = ExcelService._select_and_rename(
            dataframe,
            mapping,
        )
        normalized = ExcelService._remove_empty_rows(normalized)

        if normalized.empty:
            return []
        ExcelService._validate_text_columns(
            normalized,
            {"name"},
            "المنتجات",
        )
        ExcelService._validate_numeric_columns(
            normalized,
            {"stock", "sold"},
            "المنتجات",
        )

        return normalized.fillna("").to_dict(orient="records")

    @staticmethod
    def _select_and_rename(dataframe, mapping):
        source_columns = list(mapping.values())
        renamed = dataframe[source_columns].copy()
        renamed = renamed.rename(
            columns={
                source: canonical
                for canonical, source in mapping.items()
            }
        )

        return renamed[list(mapping)]

    @staticmethod
    def _validate_text_columns(dataframe, columns, dataset_name):
        for column in columns:
            missing_values = (
                dataframe[column].isna()
                | dataframe[column].astype(str).str.strip().eq("")
            )

            if missing_values.any():
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"يحتوي الحقل {column} في بيانات "
                        f"{dataset_name} على قيم فارغة."
                    ),
                )

            dataframe[column] = (
                dataframe[column].astype(str).str.strip()
            )

    @staticmethod
    def _validate_numeric_columns(
        dataframe,
        columns,
        dataset_name,
    ):
        for column in columns:
            cleaned = (
                dataframe[column]
                .astype(str)
                .str.translate(
                    str.maketrans(
                        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
                        "01234567890123456789",
                    )
                )
                .str.replace(",", "", regex=False)
                .str.replace("٬", "", regex=False)
                .str.replace("٫", ".", regex=False)
                .str.replace(
                    r"(?i)\s*(sar|ريال(?:\s+سعودي)?|ر\.?\s*س\.?)\s*",
                    "",
                    regex=True,
                )
                .str.strip()
            )
            converted = pd.to_numeric(
                cleaned,
                errors="coerce",
            )

            if converted.isna().any() or not converted.map(isfinite).all():
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"يجب أن يحتوي الحقل {column} في بيانات "
                        f"{dataset_name} على أرقام صالحة فقط."
                    ),
                )

            if converted.lt(0).any():
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"يجب ألا يحتوي الحقل {column} في بيانات "
                        f"{dataset_name} على قيم سالبة."
                    ),
                )

            if column in {"stock", "sold"} and converted.mod(1).ne(0).any():
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"يجب أن يحتوي الحقل {column} في بيانات "
                        f"{dataset_name} على أعداد صحيحة فقط."
                    ),
                )

            dataframe[column] = converted

    @staticmethod
    def _validate_required_values(
        dataframe,
        columns,
        dataset_name,
    ):
        for column in columns:
            missing_values = (
                dataframe[column].isna()
                | dataframe[column].astype(str).str.strip().eq("")
            )

            if missing_values.any():
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"يحتوي الحقل {column} في بيانات "
                        f"{dataset_name} على قيم فارغة."
                    ),
                )

    @staticmethod
    def _remove_empty_rows(dataframe):
        cleaned = dataframe.replace(r"^\s*$", pd.NA, regex=True)

        return cleaned.dropna(how="all").reset_index(drop=True)

    @staticmethod
    def _normalize_status(value):
        text = str(value).strip()
        normalized = ExcelService._normalize_label(text)

        return ExcelService.STATUS_ALIASES.get(
            normalized,
            text,
        )

    @staticmethod
    def _normalize_date(value):
        if pd.isna(value):
            return ""

        if isinstance(value, pd.Timestamp):
            return value.isoformat()

        return str(value).strip()

    @staticmethod
    def _normalize_optional_text(value):
        if pd.isna(value):
            return ""

        return str(value).strip()

    @staticmethod
    def _normalize_identifier(value):
        if pd.isna(value):
            return ""

        if isinstance(value, float) and value.is_integer():
            return int(value)

        return value.strip() if isinstance(value, str) else value

    @staticmethod
    def _missing_order_columns_message(missing):
        ordered_columns = [
            column
            for column in ExcelService.ORDER_OUTPUT_COLUMNS
            if column in missing
        ]
        display_names = [
            ExcelService.ORDER_DISPLAY_NAMES[column]
            for column in ordered_columns
        ]

        return (
            "تعذر تحليل الملف. الأعمدة المطلوبة غير الموجودة: "
            f"{'، '.join(display_names)}."
        )

    @staticmethod
    def _missing_columns_message(
        dataset_name,
        missing,
        aliases,
        sheet_name,
    ):
        descriptions = []

        for canonical in sorted(missing):
            canonical_aliases = aliases[canonical]
            examples_to_show = canonical_aliases[:2]
            arabic_example = next(
                (
                    alias
                    for alias in canonical_aliases
                    if re.search(r"[\u0600-\u06ff]", alias)
                ),
                None,
            )

            if (
                arabic_example
                and arabic_example not in examples_to_show
            ):
                examples_to_show.append(arabic_example)

            examples = " / ".join(examples_to_show)
            descriptions.append(
                f"{canonical} (مثل: {examples})"
            )

        return (
            f"تعذر تجهيز بيانات {dataset_name} من ورقة "
            f"{sheet_name}. الحقول المطلوبة غير الموجودة: "
            f"{'، '.join(descriptions)}."
        )
