"""Regression coverage for the actual misclassified catalog families."""
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from decimal import Decimal
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, SimpleTestCase
from .models import Distributor, Product
from .services.catalog_sections import read_audited_sections


class AuditedClassificationDataTests(SimpleTestCase):
    def test_all_reviewed_rows_are_unique_and_have_valid_categories(self):
        rows = read_audited_sections(8)
        self.assertEqual(len(rows), 4537)
        self.assertEqual(len({r['id'] for r in rows.values()}), 4537)
        with self.assertRaises(ValueError):
            read_audited_sections(9)

    def test_regressions_use_product_purpose_not_incidental_words(self):
        rows = read_audited_sections(8)
        expected = {
            '00024215': ('Абразивы', 'Шлифовальные круги и диски'),
            '00025619': ('Расходники', 'Прочие расходные материалы'),
            '00028326': ('Расходники', 'Очистители и смазки'),
            '00028315': ('Краски аэрозольные', 'Краски аэрозольные'),
            '00-00017414': ('Антикоры', 'Антикоры и антигравий'),
            '00-00008459': ('Отвердители', 'Отвердители'),
            '00025940': ('Расходники', 'Средства индивидуальной защиты'),
            '00-00003161': ('Инструменты', 'Шлифовальные блоки и оснастка'),
            '00-00016779': ('Грунтовки', 'Грунтовки'),
            '00-00004183': ('Инструменты', 'Тележки инструментальные'),
            '9192156': ('Абразивы', 'Листы, полосы, рулоны и ленты'),
            '00-00002088': ('Краски 2K', 'Краски 2К'),
            '00-00010880': ('Краски 2K', 'Краски 2К'),
            '00-00010065': ('Краски базовые', 'Колеровочные компоненты'),
            '00-00010122': ('Расходники', 'Добавки и вспомогательные составы'),
        }
        for sku, pair in expected.items():
            with self.subTest(sku=sku):
                self.assertEqual((rows[sku]['category'], rows[sku]['group_name']), pair)

    def test_unknown_or_test_records_are_not_classified_by_guessing(self):
        rows = read_audited_sections(8)
        self.assertNotIn('NEW-MOCK-SKU', rows)
        self.assertNotIn('00-00020196', rows)


class AuditedClassificationCommandTests(TestCase):
    def setUp(self):
        self.distributor = Distributor.objects.create(pk=8, name='AutoTerra', inn='1234567890')
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.backup = Path(self.temp.name) / 'before.json'
        actual = read_audited_sections(8)
        self.rows = {sku: actual[sku] for sku in ('00024215', '00025619', '00028326', '00-00004183')}
        self.products = []
        for sku, row in self.rows.items():
            self.products.append(Product.objects.create(pk=row['id'],distributor=self.distributor,
                sku=sku,name=row['name'],category='Краски базовые',group_name='Старая группа',category_locked=True,
                brand='Клиентский бренд',price=Decimal('123.45'),quantity=7,status='inStock'))
        self.mock_reader = patch('api.management.commands.repair_catalog_sections.read_audited_sections', return_value=self.rows)
        self.reader_mock = self.mock_reader.start()
        self.addCleanup(self.mock_reader.stop)

    def run_command(self, **kwargs):
        output = io.StringIO()
        call_command('repair_catalog_sections',audited=True,distributor=8,stdout=output,**kwargs)
        return output.getvalue()

    def test_dry_run_apply_repeat_and_every_other_field_unchanged(self):
        before={p.pk:Product.objects.values().get(pk=p.pk) for p in self.products}
        output=self.run_command()
        self.assertIn('изменений: 4',output)
        self.assertFalse(self.backup.exists())
        self.assertEqual(Product.objects.values().get(pk=self.products[0].pk),before[self.products[0].pk])
        self.run_command(apply=True,backup=str(self.backup))
        self.assertEqual(len(json.loads(self.backup.read_text())['changes']),4)
        for product in self.products:
            after=Product.objects.values().get(pk=product.pk)
            for key in after.keys()-{'category','group_name','search_text','updated_at'}:
                self.assertEqual(after[key],before[product.pk][key],key)
        self.assertIn('изменений: 0',self.run_command())
        self.assertEqual(self.client.get('/api/products/',{'category':'Краски базовые'}).json()['results'],[])
        self.assertEqual(self.client.get('/api/products/',{'category':'Абразивы'}).json()['count'],1)

    def test_reused_article_or_changed_name_aborts_before_backup(self):
        for mutation in ({'name':'Другой товар'},{'sku':'OTHER'}):
            with self.subTest(mutation=mutation):
                p=self.products[0]
                Product.objects.filter(pk=p.pk).update(**mutation)
                with self.assertRaises(CommandError):
                    self.run_command(apply=True,backup=str(self.backup))
                self.assertFalse(self.backup.exists())
                self.assertFalse(Product.objects.exclude(group_name='Старая группа').exists())
                Product.objects.filter(pk=p.pk).update(name=self.rows['00024215']['name'],sku='00024215')

    def test_verified_branded_name_is_accepted_without_relaxing_other_name_checks(self):
        row = read_audited_sections(8)['00-00018505']
        self.assertEqual(row['accepted_names'], [
            '2205 Покрытие противопылевое липкое для стен ОСК 2STN 5л.'])
        product = Product.objects.create(pk=row['id'],distributor=self.distributor,
            sku='00-00018505',name=row['accepted_names'][0],category='Краски базовые',brand='2STN')
        self.reader_mock.return_value = {product.sku: row}
        self.run_command(apply=True,backup=str(self.backup))
        product.refresh_from_db()
        self.assertEqual((product.category,product.group_name,product.name,product.brand),
            ('Расходники','Маскировка и укрытие',row['accepted_names'][0],'2STN'))

    def test_uncovered_records_are_listed_and_untouched(self):
        p=Product.objects.create(distributor=self.distributor,sku='UNREVIEWED',name='Неизвестный товар',category='Инструменты')
        output=self.run_command(apply=True,backup=str(self.backup))
        self.assertIn('Вне проверенного списка:',output)
        self.assertIn('UNREVIEWED',output)
        p.refresh_from_db()
        self.assertEqual(p.category,'Инструменты')
        self.assertFalse(p.category_locked)

    def test_missing_backup_aborts(self):
        with self.assertRaises(CommandError):self.run_command(apply=True)
        self.assertFalse(self.backup.exists())
