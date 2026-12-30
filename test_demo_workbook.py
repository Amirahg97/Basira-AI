import asyncio
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi import UploadFile
from openpyxl import load_workbook

from backend.app.services.excel_service import ExcelService
from scripts.create_demo_workbook import create_demo_workbook


class DemoWorkbookTests(unittest.TestCase):
    def test_generates_a_workbook_from_the_existing_example_data(self):
        with TemporaryDirectory() as temporary_directory:
            destination = Path(temporary_directory) / "basira-demo.xlsx"

            created = create_demo_workbook(destination)
            workbook = load_workbook(created, read_only=True)

            self.assertEqual(created, destination)
            self.assertEqual(workbook.sheetnames, ["Orders", "Products"])
            self.assertEqual(workbook["Orders"].max_row, 4)
            self.assertEqual(workbook["Products"].max_row, 4)

    def test_generated_workbook_is_accepted_by_the_existing_analyzer(self):
        with TemporaryDirectory() as temporary_directory:
            destination = Path(temporary_directory) / "basira-demo.xlsx"
            create_demo_workbook(destination)
            upload = UploadFile(
                file=BytesIO(destination.read_bytes()),
                filename="basira-demo.xlsx",
            )

            result = asyncio.run(ExcelService.read_store_file(upload))

            self.assertEqual(len(result["orders"]), 3)
            self.assertEqual(len(result["products"]), 3)
            self.assertEqual(result["orders"][2]["customer"], "Maha")


if __name__ == "__main__":
    unittest.main()
