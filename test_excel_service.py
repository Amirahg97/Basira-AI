from io import BytesIO
import unittest
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd
from fastapi import HTTPException, UploadFile

from backend.app.services.excel_service import ExcelService


def workbook_bytes(sheets):
    content = BytesIO()

    with pd.ExcelWriter(content, engine="openpyxl") as writer:
        for sheet_name, dataframe in sheets.items():
            dataframe.to_excel(
                writer,
                sheet_name=sheet_name,
                index=False,
            )

    return content.getvalue()


async def read_workbook(content):
    upload = UploadFile(
        file=BytesIO(content),
        filename="store.xlsx",
    )

    return await ExcelService.read_store_file(upload)


class ExcelNormalizationTests(unittest.IsolatedAsyncioTestCase):
    async def test_standard_layout_is_normalized(self):
        content = workbook_bytes(
            {
                "Orders": pd.DataFrame(
                    [
                        {
                            "Customer": "Ahmed",
                            "Order ID": 1001,
                            "Status": "Delayed",
                            "Total": 320,
                            "Date": "2026-01-01",
                            "Unused Notes": "ignore me",
                        }
                    ]
                ),
                "Products": pd.DataFrame(
                    [
                        {
                            "Product Name": "Notebook",
                            "Stock": 2,
                            "Units Sold": 80,
                            "Supplier": "ignored",
                        }
                    ]
                ),
            }
        )

        result = await read_workbook(content)

        self.assertEqual(
            result["orders"][0],
            {
                "order_id": 1001,
                "customer": "Ahmed",
                "status": "Delayed",
                "sales": 320,
                "city": "",
                "date": "2026-01-01",
            },
        )
        self.assertEqual(
            result["products"][0],
            {
                "name": "Notebook",
                "stock": 2,
                "sold": 80,
            },
        )

    async def test_arabic_layout_and_sheet_names_are_detected(self):
        content = workbook_bytes(
            {
                "بيانات المتجر": pd.DataFrame(
                    [
                        {
                            "رقم الطلب": 44,
                            "العميل": "مها",
                            "الحالة": "متأخر",
                            "المبيعات": 760,
                            "المدينة": "الرياض",
                            "تاريخ الطلب": "2026-02-01",
                        }
                    ]
                ),
                "المخزون الحالي": pd.DataFrame(
                    [
                        {
                            "اسم المنتج": "دفتر",
                            "كمية المخزون": 3,
                            "الكمية المباعة": 25,
                        }
                    ]
                ),
            }
        )

        result = await read_workbook(content)

        self.assertEqual(result["orders"][0]["customer"], "مها")
        self.assertEqual(result["orders"][0]["status"], "Delayed")
        self.assertEqual(result["orders"][0]["sales"], 760)
        self.assertEqual(result["orders"][0]["city"], "الرياض")
        self.assertEqual(result["products"][0]["name"], "دفتر")
        self.assertEqual(result["products"][0]["stock"], 3)

    async def test_aliases_and_fuzzy_headers_are_detected(self):
        content = workbook_bytes(
            {
                "Export": pd.DataFrame(
                    [
                        {
                            "Customer Full Name": "Sara",
                            "Order Number": "A-9",
                            "Order Statuz": "Shipped",
                            "Gross Revenue": 540,
                            "Purchased Date": "2026-03-01",
                            "Random Field": "ignored",
                        }
                    ]
                )
            }
        )

        result = await read_workbook(content)
        order = result["orders"][0]

        self.assertEqual(order["customer"], "Sara")
        self.assertEqual(order["order_id"], "A-9")
        self.assertEqual(order["status"], "Shipped")
        self.assertEqual(order["sales"], 540)
        self.assertNotIn("Random Field", order)
        self.assertEqual(result["products"], [])

    async def test_alternative_english_columns_are_normalized(self):
        content = workbook_bytes(
            {
                "Commerce Export": pd.DataFrame(
                    [
                        {
                            "ORDER_ID": "B-20",
                            "Client": "Maha",
                            "Order Status": "Processing",
                            "Order Value": "1,250 SAR",
                            "Location": "Riyadh",
                            "Created At": "2026-04-01",
                            "Unknown Metric": 99,
                        },
                        {
                            "ORDER_ID": None,
                            "Client": None,
                            "Order Status": None,
                            "Order Value": None,
                            "Location": None,
                            "Created At": None,
                            "Unknown Metric": None,
                        },
                    ]
                )
            }
        )

        result = await read_workbook(content)

        self.assertEqual(
            result["orders"],
            [
                {
                    "order_id": "B-20",
                    "customer": "Maha",
                    "status": "Processing",
                    "sales": 1250,
                    "city": "Riyadh",
                    "date": "2026-04-01",
                }
            ],
        )

    async def test_missing_required_fields_are_explained(self):
        content = workbook_bytes(
            {
                "Anything": pd.DataFrame(
                    [{"Customer Name": "Ahmed", "Amount": 100}]
                )
            }
        )

        with self.assertRaises(HTTPException) as context:
            await read_workbook(content)

        self.assertEqual(context.exception.status_code, 400)
        self.assertIn("رقم الطلب", context.exception.detail)
        self.assertIn("حالة الطلب", context.exception.detail)

    async def test_invalid_numeric_values_are_rejected(self):
        content = workbook_bytes(
            {
                "Sales Data": pd.DataFrame(
                    [
                        {
                            "Order ID": 1,
                            "Customer": "Ahmed",
                            "Status": "Delayed",
                            "Revenue": "not-a-number",
                        }
                    ]
                )
            }
        )

        with self.assertRaises(HTTPException) as context:
            await read_workbook(content)

        self.assertEqual(context.exception.status_code, 400)
        self.assertIn("sales", context.exception.detail)

    async def test_empty_excel_sheet_is_rejected(self):
        content = workbook_bytes(
            {
                "Orders": pd.DataFrame(
                    columns=[
                        "Order ID",
                        "Customer",
                        "Status",
                        "Sales",
                    ]
                )
            }
        )

        with self.assertRaises(HTTPException) as context:
            await read_workbook(content)

        self.assertEqual(context.exception.status_code, 400)
        self.assertIn(
            "لا يحتوي على بيانات",
            context.exception.detail,
        )

    async def test_arabic_decimal_currency_values_are_normalized(self):
        content = workbook_bytes(
            {
                "Orders": pd.DataFrame(
                    [
                        {
                            "Order ID": 1,
                            "Customer": "مها",
                            "Status": "Completed",
                            "Sales": "١٬٢٥٠٫٧٥ ر.س",
                        }
                    ]
                )
            }
        )

        result = await read_workbook(content)

        self.assertEqual(result["orders"][0]["sales"], 1250.75)

    async def test_negative_sales_are_rejected(self):
        content = workbook_bytes(
            {
                "Orders": pd.DataFrame(
                    [
                        {
                            "Order ID": 1,
                            "Customer": "Maha",
                            "Status": "Completed",
                            "Sales": -50,
                        }
                    ]
                )
            }
        )

        with self.assertRaises(HTTPException) as context:
            await read_workbook(content)

        self.assertEqual(context.exception.status_code, 400)
        self.assertIn("سالبة", context.exception.detail)

    async def test_fractional_inventory_quantities_are_rejected(self):
        content = workbook_bytes(
            {
                "Orders": pd.DataFrame(
                    [
                        {
                            "Order ID": 1,
                            "Customer": "Maha",
                            "Status": "Completed",
                            "Sales": 50,
                        }
                    ]
                ),
                "Products": pd.DataFrame(
                    [{"name": "Notebook", "stock": 1.5, "sold": 2}]
                ),
            }
        )

        with self.assertRaises(HTTPException) as context:
            await read_workbook(content)

        self.assertEqual(context.exception.status_code, 400)
        self.assertIn("أعداد صحيحة", context.exception.detail)

    async def test_oversized_upload_is_rejected_and_closed(self):
        content = workbook_bytes(
            {
                "Orders": pd.DataFrame(
                    [
                        {
                            "Order ID": 1,
                            "Customer": "Maha",
                            "Status": "Completed",
                            "Sales": 50,
                        }
                    ]
                )
            }
        )
        upload = UploadFile(file=BytesIO(content), filename="store.xlsx")

        with patch.object(ExcelService, "MAX_UPLOAD_BYTES", len(content) - 1):
            with self.assertRaises(HTTPException) as context:
                await ExcelService.read_store_file(upload)

        self.assertEqual(context.exception.status_code, 413)
        self.assertTrue(upload.file.closed)

    async def test_invalid_xlsx_is_rejected_without_parser_details(self):
        with self.assertRaises(HTTPException) as context:
            await read_workbook(b"not-a-real-excel-file")

        self.assertEqual(context.exception.status_code, 400)
        self.assertIn("تالف", context.exception.detail)
        self.assertNotIn("File is not a zip file", context.exception.detail)

    async def test_zip_expansion_limit_is_enforced(self):
        archive = BytesIO()

        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as workbook:
            workbook.writestr("xl/worksheet.xml", "A" * 2048)

        with patch.object(ExcelService, "MAX_UNCOMPRESSED_BYTES", 1024):
            with self.assertRaises(HTTPException) as context:
                await read_workbook(archive.getvalue())

        self.assertEqual(context.exception.status_code, 400)
        self.assertIn("فك الضغط", context.exception.detail)

    async def test_sheet_count_limit_is_enforced(self):
        order = pd.DataFrame(
            [
                {
                    "Order ID": 1,
                    "Customer": "Maha",
                    "Status": "Completed",
                    "Sales": 50,
                }
            ]
        )
        content = workbook_bytes({"Orders": order, "Extra": order})

        with patch.object(ExcelService, "MAX_WORKBOOK_SHEETS", 1):
            with self.assertRaises(HTTPException) as context:
                await read_workbook(content)

        self.assertEqual(context.exception.status_code, 400)
        self.assertIn("عدد الأوراق", context.exception.detail)

    async def test_row_count_limit_is_enforced(self):
        content = workbook_bytes(
            {
                "Orders": pd.DataFrame(
                    [
                        {
                            "Order ID": index,
                            "Customer": "Maha",
                            "Status": "Completed",
                            "Sales": 50,
                        }
                        for index in (1, 2)
                    ]
                )
            }
        )

        with patch.object(ExcelService, "MAX_ROWS_PER_SHEET", 1):
            with self.assertRaises(HTTPException) as context:
                await read_workbook(content)

        self.assertEqual(context.exception.status_code, 400)
        self.assertIn("صف", context.exception.detail)


if __name__ == "__main__":
    unittest.main()
