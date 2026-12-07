import io
import json
import os
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from openpyxl import Workbook, load_workbook

from .models import Distributor, Product
from .services.catalog_sync import sync_catalog
from .services.product_import import (
    parse_product_brands_workbook, parse_products_workbook, upsert_products,
)
from .test_product_import_1c import one_c_workbook, item


def workbook(headers, rows):
    book = Workbook()
    sheet = book.active
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    stream = io.BytesIO()
    book.save(stream)
    stream.seek(0)
    return stream


class CatalogMetadataTests(TestCase):
    def setUp(self):
        self.distributor = Distributor.objects.create(name="Каталог", inn="1234567890")
        self.other = Distributor.objects.create(name="Другой", inn="9876543210")

    def product(self, **fields):
        defaults = dict(distributor=self.distributor, sku="9192156", name="MRK Goldflex P320",
                        brand="AutoTerra", category="Абразивы", price=Decimal("35.07"),
                        quantity=184, status="onOrder")
        defaults.update(fields)
        return Product.objects.create(**defaults)

    def test_new_product_without_brand_does_not_invent_manufacturer(self):
        products, errors = parse_products_workbook(workbook(["Код", "Наименование"], [["A", "Круг"]]))
        self.assertEqual(errors, [])
        upsert_products(self.distributor, products)
        product = Product.objects.get(sku="A")
        self.assertEqual(product.brand, "")
        self.assertEqual(product.quantity, 0)
        self.assertEqual(product.status, "outOfStock")

    def test_blank_brand_preserves_existing_real_manufacturer(self):
        product = self.product(brand="Mirka")
        products, errors = parse_products_workbook(workbook(
            ["Код", "Наименование", "Бренд"], [[product.sku, product.name, ""]]))
        self.assertEqual(errors, [])
        upsert_products(self.distributor, products)
        product.refresh_from_db()
        self.assertEqual(product.brand, "Mirka")
        self.assertEqual(product.quantity, 184)
        self.assertEqual(product.price, Decimal("35.07"))

    def test_stock_report_overrides_blanket_on_order_for_positive_stock(self):
        for sku, qty, expected in [("A", 184, "inStock"), ("B", 2, "low"), ("C", 0, "onOrder")]:
            products, errors = parse_products_workbook(workbook(
                ["Код", "Наименование", "Бренд", "Остаток", "Наличие"],
                [[sku, "Круг", "Mirka", qty, "Под заказ"]]))
            self.assertEqual(errors, [])
            upsert_products(self.distributor, products)
            self.assertEqual(Product.objects.get(sku=sku).status, expected)

    def test_zero_stock_and_blank_status_do_not_become_in_stock(self):
        for value in (None, "В наличии", "Мало"):
            products, errors = parse_products_workbook(workbook(
                ["Код", "Наименование", "Остаток", "Наличие"], [["A", "Круг", 0, value]]))
            self.assertEqual(errors, [])
            upsert_products(self.distributor, products)
            self.assertEqual(Product.objects.get(sku="A").status, "outOfStock")

    def test_blank_status_uses_real_stock_and_unknown_status_is_rejected(self):
        products, errors = parse_products_workbook(workbook(
            ["Код", "Наименование", "Остаток", "Наличие"], [["A", "Круг", 184, ""], ["B", "Круг", 1, "неизвестно"]]))
        self.assertEqual(len(products), 1)
        self.assertTrue(any("неизвестный статус" in error for error in errors))
        upsert_products(self.distributor, products)
        self.assertEqual(Product.objects.get(sku="A").status, "inStock")

    def test_json_sync_keeps_authoritative_brand_and_actual_availability(self):
        result = sync_catalog(self.distributor, [{"sku": "A", "name": "Круг", "brand": "Mirka", "quantity": 184, "status": "onOrder"}])
        self.assertEqual(result["errors"], [])
        product = Product.objects.get(sku="A")
        self.assertEqual((product.brand, product.status, product.quantity), ("Mirka", "inStock", 184))
        sync_catalog(self.distributor, [{"sku": "B", "name": "Круг"}])
        self.assertEqual(Product.objects.get(sku="B").brand, "")

    def test_one_c_multiband_brand_column_and_code_not_manufacturer_article(self):
        book = load_workbook(one_c_workbook([item(code="000001", article="ARTICLE-1", quantity=184, status="Под заказ")]))
        sheet = book.active
        sheet["W6"], sheet["W7"] = "Бренд", "Mirka"
        stream = io.BytesIO()
        book.save(stream)
        stream.seek(0)
        products, errors = parse_products_workbook(stream)
        self.assertEqual(errors, [])
        upsert_products(self.distributor, products)
        product = Product.objects.get(sku="000001")
        self.assertEqual((product.brand, product.status), ("Mirka", "inStock"))
        stream.seek(0)
        brands, errors = parse_product_brands_workbook(stream)
        self.assertEqual((brands, errors), ({"000001": "Mirka"}, []))

    def test_brand_file_keeps_leading_zeros_and_detects_conflicts(self):
        brands, errors = parse_product_brands_workbook(workbook(
            ["Артикул", "Код", "Бренд"], [["ARTICLE", "000001", "Mirka"], ["OTHER", "000002", ""]]))
        self.assertEqual((brands, errors), ({"000001": "Mirka"}, []))
        _, errors = parse_product_brands_workbook(workbook(
            ["Код", "Бренд"], [["000001", "Mirka"], ["000001", "ROXTOP"]]))
        self.assertTrue(errors)

    def test_dry_run_does_not_touch_database(self):
        product = self.product()
        before = Product.objects.values().get(pk=product.pk)
        out = io.StringIO()
        call_command("repair_catalog_metadata", distributor=self.distributor.pk, stdout=out)
        self.assertEqual(Product.objects.values().get(pk=product.pk), before)
        self.assertIn("наличие: 1", out.getvalue())

    def test_stock_repair_scoped_idempotent_and_never_invents_quantities_or_brands(self):
        product = self.product()
        preorder = self.product(sku="ZERO", quantity=0)
        other = self.product(distributor=self.other)
        with TemporaryDirectory() as directory:
            backup = Path(directory) / "before.json"
            call_command("repair_catalog_metadata", distributor=self.distributor.pk, apply=True, backup=str(backup), stdout=io.StringIO())
            snapshot = json.loads(backup.read_text())
            self.assertEqual(snapshot["changes"][0]["before"]["status"], "onOrder")
            self.assertEqual(os.stat(backup).st_mode & 0o777, 0o600)
            call_command("repair_catalog_metadata", distributor=self.distributor.pk, apply=True,
                         backup=str(Path(directory) / "again.json"), stdout=io.StringIO())
            self.assertFalse((Path(directory) / "again.json").exists())
        product.refresh_from_db()
        preorder.refresh_from_db()
        other.refresh_from_db()
        self.assertEqual((product.status, product.quantity, product.brand, product.price), ("inStock", 184, "AutoTerra", Decimal("35.07")))
        self.assertEqual(preorder.status, "onOrder")
        self.assertEqual(other.status, "onOrder")

    def test_brand_repair_changes_only_listed_manufacturers_and_refreshes_search(self):
        product = self.product(status="inStock")
        untouched = self.product(sku="KEEP", brand="RealBrand", status="inStock")
        with TemporaryDirectory() as directory:
            source = Path(directory) / "brands.xlsx"
            source.write_bytes(workbook(["Код", "Бренд"], [[product.sku, "Mirka"]]).getvalue())
            call_command("repair_catalog_metadata", distributor=self.distributor.pk, brands_file=str(source),
                         apply=True, backup=str(Path(directory) / "before.json"), stdout=io.StringIO())
        product.refresh_from_db()
        untouched.refresh_from_db()
        self.assertEqual(product.brand, "Mirka")
        self.assertIn("mirka", product.search_text)
        self.assertEqual((product.name, product.price, product.quantity), ("MRK Goldflex P320", Decimal("35.07"), 184))
        self.assertEqual(untouched.brand, "RealBrand")
        response = self.client.get("/api/products/", {"brand": "Mirka"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([(row["sku"], row["brand"], row["status"])
                          for row in response.json()["results"]], [(product.sku, "Mirka", "inStock")])

    def test_unknown_codes_abort_before_any_stock_or_brand_write(self):
        product = self.product()
        with TemporaryDirectory() as directory:
            source = Path(directory) / "brands.xlsx"
            source.write_bytes(workbook(["Код", "Бренд"], [["UNKNOWN", "Mirka"]]).getvalue())
            with self.assertRaises(CommandError):
                call_command("repair_catalog_metadata", distributor=self.distributor.pk, brands_file=str(source),
                             apply=True, backup=str(Path(directory) / "before.json"), stdout=io.StringIO())
            self.assertFalse((Path(directory) / "before.json").exists())
        product.refresh_from_db()
        self.assertEqual(product.status, "onOrder")

    def test_brands_only_preserves_availability_and_all_other_product_data(self):
        product = self.product()
        before = Product.objects.values().get(pk=product.pk)
        with TemporaryDirectory() as directory:
            source = Path(directory) / "brands.xlsx"
            source.write_bytes(workbook(["Код", "Бренд"], [[product.sku, "Mirka"]]).getvalue())
            call_command("repair_catalog_metadata", distributor=self.distributor.pk, brands_file=str(source),
                         brands_only=True, apply=True, backup=str(Path(directory) / "before.json"), stdout=io.StringIO())
        after = Product.objects.values().get(pk=product.pk)
        self.assertEqual(after["brand"], "Mirka")
        for key in before.keys() - {"brand", "search_text", "updated_at"}:
            self.assertEqual(after[key], before[key], key)

    def test_brands_only_requires_a_file(self):
        with self.assertRaises(CommandError):
            call_command("repair_catalog_metadata", distributor=self.distributor.pk, brands_only=True)

    def test_existing_backup_is_never_overwritten_and_missing_backup_blocks_apply(self):
        product = self.product()
        with self.assertRaises(CommandError):
            call_command("repair_catalog_metadata", distributor=self.distributor.pk, apply=True)
        with TemporaryDirectory() as directory:
            backup = Path(directory) / "before.json"
            backup.write_text("keep me")
            with self.assertRaises(CommandError):
                call_command("repair_catalog_metadata", distributor=self.distributor.pk, apply=True, backup=str(backup), stdout=io.StringIO())
            self.assertEqual(backup.read_text(), "keep me")
        product.refresh_from_db()
        self.assertEqual(product.status, "onOrder")
