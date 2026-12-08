"""Repair catalog classification from the owner's reviewed workbook."""
import json
import os
from pathlib import Path
from collections import Counter
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from api.models import Product
from api.services.catalog_sections import read_reviewed_sections, read_audited_sections


class Command(BaseCommand):
    help = 'Разделы и группы из Excel или --audited; цены/бренды/остатки не меняются. Без --apply только проверка.'

    def add_arguments(self, parser):
        source = parser.add_mutually_exclusive_group(required=True)
        source.add_argument('--file')
        source.add_argument('--audited', action='store_true', help='Проверенное распределение АвтоТерра от 08.12.2026, версия 2.')
        parser.add_argument('--distributor', type=int, required=True)
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--backup')

    def handle(self, *args, **options):
        if options['apply'] and not options['backup']:
            raise CommandError('Для записи необходим --backup с новым JSON-файлом.')
        try:
            reviewed = (read_audited_sections(options['distributor']) if options['audited']
                        else read_reviewed_sections(options['file'], options['distributor']))
        except Exception as exc:
            raise CommandError(str(exc)) from exc
        with transaction.atomic():
            qs = Product.objects.filter(distributor_id=options['distributor'])
            if options['apply']:
                qs = qs.select_for_update()
            stored = {p.sku: p for p in qs.order_by('pk')}
            missing = sorted(set(reviewed) - set(stored))
            mismatched = [sku for sku, row in reviewed.items() if sku in stored and row['id'] != stored[sku].pk]
            renamed = [sku for sku, row in reviewed.items() if sku in stored and
                       stored[sku].name.strip() not in {n.strip() for n in
                           [row['name'], *row.get('accepted_names', [])]}] if options['audited'] else []
            if missing or mismatched or renamed:
                raise CommandError(f'Коды не найдены: {missing[:15]}; ID не совпали: {mismatched[:15]}; '
                                   f'Названия изменились: {renamed[:15]}. Ничего не изменено.')
            changed = []
            for sku, row in reviewed.items():
                product = stored[sku]
                before = {key: getattr(product, key) for key in ('category', 'group_name', 'category_locked')}
                after = dict(category=row['category'], group_name=row['group_name'], category_locked=True)
                if before != after:
                    changed.append((product, {'id': product.pk, 'sku': sku, 'before': before, 'after': after}))
            counts = Counter(row['category'] for row in reviewed.values())
            self.stdout.write(f'Проверено: {len(reviewed)}; изменений: {len(changed)}; вне файла: {len(stored)-len(reviewed)}')
            self.stdout.write(json.dumps(dict(counts), ensure_ascii=False))
            self.stdout.write('Бренды, цены, остатки и статусы наличия не меняются.')
            for sku in sorted(set(stored) - set(reviewed)):
                p = stored[sku]
                self.stdout.write('Вне проверенного списка: ' + json.dumps(
                    {'id': p.pk, 'sku': sku, 'name': p.name, 'category': p.category, 'group_name': p.group_name,
                     'is_active': p.is_active}, ensure_ascii=False))
            for _, change in changed[:10]:
                self.stdout.write(json.dumps(change, ensure_ascii=False))
            if not options['apply']:
                self.stdout.write('Предпросмотр. База не изменена.')
                return
            if not changed:
                self.stdout.write('Изменений нет.')
                return
            try:
                fd = os.open(Path(options['backup']), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, 'w', encoding='utf-8') as output:
                    json.dump({'created_at': timezone.now().isoformat(), 'distributor': options['distributor'],
                               'changes': [change for _, change in changed]}, output, ensure_ascii=False, indent=2)
                    output.flush()
                    os.fsync(output.fileno())
            except OSError as exc:
                raise CommandError(f'Резервная копия не создана; база не изменена: {exc}') from exc
            for product, change in changed:
                for key, value in change['after'].items():
                    setattr(product, key, value)
                product.save(update_fields=list(change['after']))
            self.stdout.write(self.style.SUCCESS(f'Обновлено: {len(changed)}. Резервная копия: {options["backup"]}'))
