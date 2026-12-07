"""Repair existing catalog from physical stock and an authoritative brand sheet."""
import json
import os
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from api.models import Distributor, Product
from api.services.catalog_availability import quantity_status
from api.services.product_import import parse_product_brands_workbook


class Command(BaseCommand):
    help = "Проверить/исправить наличие и бренды. По умолчанию только предварительный просмотр."

    def add_arguments(self, parser):
        parser.add_argument("--distributor", type=int, required=True)
        parser.add_argument("--brands-file", help="Excel с колонками Код и Бренд; без файла бренды не меняются")
        parser.add_argument("--brands-only", action="store_true", help="Менять только бренды, не трогать наличие")
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--backup", help="Новый JSON-файл резервной копии, обязателен с --apply")

    def handle(self, *args, **options):
        if not Distributor.objects.filter(pk=options["distributor"]).exists():
            raise CommandError("Дистрибьютор не найден.")
        if options["apply"] and not options["backup"]:
            raise CommandError("Для записи укажите --backup /путь/к/новому-файлу.json")
        if options["brands_only"] and not options["brands_file"]:
            raise CommandError("Для --brands-only укажите --brands-file.")
        brands = {}
        if options["brands_file"]:
            try:
                brands, errors = parse_product_brands_workbook(options["brands_file"])
            except Exception as exc:
                raise CommandError(f"Не удалось прочитать Excel: {exc}") from exc
            if errors:
                raise CommandError("\n".join(errors[:20]))
            if not brands:
                raise CommandError("В файле нет заполненных брендов. Ничего не изменено.")
        with transaction.atomic():
            catalog = Product.objects.filter(distributor_id=options["distributor"]).order_by("pk")
            if options["apply"]:
                catalog = catalog.select_for_update()
            products = list(catalog)
            known = {product.sku for product in products}
            unknown = sorted(set(brands) - known)
            if unknown:
                raise CommandError("Коды не найдены у дистрибьютора; проверьте колонку Код: " + ", ".join(unknown[:20]))
            changes = []
            brand_count = stock_count = 0
            for product in products:
                brand = brands.get(product.sku, product.brand)
                status = (quantity_status(product.quantity)
                          if not options["brands_only"] and product.quantity > 0 and product.status == "onOrder" else product.status)
                if brand == product.brand and status == product.status:
                    continue
                brand_count += brand != product.brand
                stock_count += status != product.status
                changes.append((product, {"id": product.pk, "sku": product.sku, "quantity": product.quantity,
                    "before": {"brand": product.brand, "status": product.status},
                    "after": {"brand": brand, "status": status}}))
            self.stdout.write(f"Дистрибьютор: {options['distributor']}; товаров: {len(products)}")
            self.stdout.write(f"Изменятся бренды: {brand_count}; наличие: {stock_count}; товаров всего: {len(changes)}")
            for _, change in changes[:10]:
                self.stdout.write(json.dumps(change, ensure_ascii=False))
            if not options["apply"]:
                self.stdout.write("Предпросмотр: база не изменена. Для записи добавьте --apply --backup <новый файл.json>.")
                return
            if not changes:
                self.stdout.write("Изменения не требуются.")
                return
            backup = Path(options["backup"])
            snapshot = {"created_at": timezone.now().isoformat(), "distributor_id": options["distributor"],
                        "changes": [change for _, change in changes]}
            try:
                fd = os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as output:
                    json.dump(snapshot, output, ensure_ascii=False, indent=2)
                    output.flush()
                    os.fsync(output.fileno())
            except OSError as exc:
                raise CommandError(f"Не удалось создать резервную копию; база не изменена: {exc}") from exc
            for product, change in changes:
                product.brand = change["after"]["brand"]
                product.status = change["after"]["status"]
                fields = ["brand"] if options["brands_only"] else ["brand", "status"]
                product.save(update_fields=fields)
            self.stdout.write(self.style.SUCCESS(f"Исправлено товаров: {len(changes)}. Резервная копия: {backup}"))
