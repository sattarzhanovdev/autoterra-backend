import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from decimal import Decimal
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.contrib.auth.models import User
from openpyxl import Workbook
from .models import Distributor, Product, AuthToken
from .services.catalog_sections import read_reviewed_sections, SECTIONS
from .services.product_import import parse_products_workbook, upsert_products
from .services.catalog_sync import sync_catalog
from .views import _process_cml_import


def make_book(path, rows):
    book = Workbook()
    sheet = book.active
    sheet.title = 'Каталог'
    sheet.append(['id','distributor_id','Артикул','Бренд','Наименование','Раздел','Подкатегория'])
    for row in rows:
        sheet.append(row)
    book.save(path)


class CatalogSectionsTests(TestCase):
    def setUp(self):
        self.distributor = Distributor.objects.create(name='Тест',inn='1234567890')
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'sections.xlsx'
        self.backup = Path(self.temp.name)/'before.json'

    def product(self, sku, name, **kwargs):
        return Product.objects.create(distributor=self.distributor,sku=sku,name=name,
            category='Краски базовые',group_name='001.Краски',brand='Mirka',price=Decimal('123.45'),quantity=15,
            status='inStock',**kwargs)

    def row(self, product, section='Оборудование и мебель', group='Верстаки и комплектующие'):
        return [str(product.pk), str(self.distributor.pk),product.sku,'Ignored',product.name,section,group]

    def run_command(self, **kwargs):
        return call_command('repair_catalog_sections',file=str(self.path),distributor=self.distributor.pk,
                            stdout=io.StringIO(),**kwargs)

    def test_screenshot_furniture_leaves_paints_and_price_stock_brand_unchanged(self):
        examples=[('00-00004175','01.500L-9007 Комплект полка/стенка','Верстаки и комплектующие'),
                  ('00-00004183','02.006L-9007 Тележка инструментальная','Тележки инструментальные'),
                  ('00-00015783','Кронштейн и 2 ящика','Верстаки и комплектующие')]
        products=[self.product(sku,name) for sku,name,_ in examples]
        before={p.pk:Product.objects.values().get(pk=p.pk) for p in products}
        make_book(self.path,[self.row(p,group=group) for p,(_,_,group) in zip(products,examples)])
        self.run_command(apply=True,backup=str(self.backup))
        self.assertEqual(len(json.loads(self.backup.read_text())['changes']),3)
        self.assertEqual(os.stat(self.backup).st_mode&0o777,0o600)
        for p in products:
            after=Product.objects.values().get(pk=p.pk)
            self.assertEqual(after['category'],'Инструменты')
            self.assertTrue(after['category_locked'])
            for key in after.keys()-{'category','group_name','category_locked','search_text','updated_at'}:
                self.assertEqual(before[p.pk][key],after[key],key)
        response=self.client.get('/api/products/',{'category':'Краски базовые'})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['results'],[])
        response=self.client.get('/api/products/',{'category':'Инструменты','brand':'Mirka','page_size':1})
        self.assertEqual(response.json()['count'],3)
        self.assertEqual(response.json()['results'][0]['category'],'Инструменты')

    def test_dry_run_and_repeat_apply(self):
        p=self.product('00001','Тележка')
        make_book(self.path,[self.row(p)])
        self.run_command()
        p.refresh_from_db()
        self.assertEqual(p.category,'Краски базовые')
        self.assertFalse(self.backup.exists())
        self.run_command(apply=True,backup=str(self.backup))
        second=Path(self.temp.name)/'second.json'
        self.run_command(apply=True,backup=str(second))
        self.assertFalse(second.exists())

    def test_wrong_distributor_missing_code_wrong_id_and_unknown_group_abort(self):
        p=self.product('00001','Тележка')
        original=self.row(p)
        for col,value in [(0,'999999'),(1,'99999'),(2,'MISSING'),(5,'Неверный раздел'),(6,'Неверная группа')]:
            row=original.copy();row[col]=value
            make_book(self.path,[row])
            with self.assertRaises(CommandError):
                self.run_command(apply=True,backup=str(self.backup))
            p.refresh_from_db()
            self.assertFalse(p.category_locked)
            self.assertFalse(self.backup.exists())

    def test_duplicates_and_existing_backup_abort(self):
        p=self.product('00001','Тележка')
        make_book(self.path,[self.row(p),self.row(p)])
        with self.assertRaises(CommandError): self.run_command()
        make_book(self.path,[self.row(p)])
        self.backup.write_text('keep')
        with self.assertRaises(CommandError): self.run_command(apply=True,backup=str(self.backup))
        self.assertEqual(self.backup.read_text(),'keep')
        p.refresh_from_db();self.assertFalse(p.category_locked)

    def test_unlisted_and_other_distributor_products_not_modified(self):
        p=self.product('00001','Тележка')
        keep=self.product('00002','Иной товар')
        other=Distributor.objects.create(name='Другой',inn='9876543210')
        foreign=Product.objects.create(distributor=other,sku=p.sku,name=p.name,category='Краски базовые')
        make_book(self.path,[self.row(p)])
        self.run_command(apply=True,backup=str(self.backup))
        keep.refresh_from_db();foreign.refresh_from_db()
        self.assertFalse(keep.category_locked);self.assertFalse(foreign.category_locked)

    def test_excel_and_json_sync_cannot_restore_wrong_category_but_update_prices(self):
        p=self.product('00001','Тележка',category_locked=True)
        Product.objects.filter(pk=p.pk).update(category='Инструменты',group_name='Тележки инструментальные')
        book=Workbook();sheet=book.active
        sheet.append(['Код','Название','Категория','Группа','Цена'])
        sheet.append([p.sku,p.name,'Краски базовые','001.Краски',456])
        stream=io.BytesIO();book.save(stream);stream.seek(0)
        items,errors=parse_products_workbook(stream);self.assertEqual(errors,[])
        upsert_products(self.distributor,items)
        p.refresh_from_db()
        self.assertEqual((p.category,p.group_name,p.price),('Инструменты','Тележки инструментальные',Decimal('456')))
        result=sync_catalog(self.distributor,[{'sku':p.sku,'category':'Краски базовые','groupName':'001.Краски','price':789}])
        self.assertEqual(result['errors'],[])
        p.refresh_from_db()
        self.assertEqual((p.category,p.group_name,p.price),('Инструменты','Тележки инструментальные',Decimal('789')))

    def test_mobile_bulk_upload_and_commerceml_preserve_reviewed_category(self):
        p=self.product('00001','Тележка',category_locked=True,external_id='external')
        Product.objects.filter(pk=p.pk).update(category='Инструменты',group_name='Тележки инструментальные')
        user=User.objects.create_user('dealer',password='pass')
        user.profile.role='distributor';user.profile.save()
        self.distributor.user=user;self.distributor.save()
        AuthToken.objects.create(user=user,key='dealer-token')
        response=self.client.post('/api/distributor/stock/upload/',{'items':[{
            'sku':p.sku,'category':'Краски базовые','price':456}]},content_type='application/json',
            HTTP_AUTHORIZATION='Bearer dealer-token')
        self.assertEqual(response.status_code,200)
        xml=Path(self.temp.name)/'import.xml'
        xml.write_text(f'<root><Товар><Ид>external</Ид><Артикул>{p.sku}</Артикул><Наименование>Тележка новая</Наименование></Товар></root>')
        _process_cml_import(xml,self.distributor)
        p.refresh_from_db()
        self.assertEqual((p.category,p.group_name,p.price),('Инструменты','Тележки инструментальные',Decimal('456')))

    def test_all_source_nonpaint_sections_cannot_map_to_paints(self):
        for section,groups in SECTIONS.items():
            if section!='Лакокрасочные материалы':
                self.assertFalse(set(groups.values()) & {'Краски базовые','Краски 2K'},section)
        self.assertEqual(len(SECTIONS['Лакокрасочные материалы']),11)

    def test_initial_import_of_owner_sheet_uses_same_mapping_and_locks_it(self):
        make_book(self.path,[['777',str(self.distributor.pk),'000007','Mirka','Комплект полка/стенка',
                             'Оборудование и мебель','Верстаки и комплектующие']])
        products, errors=parse_products_workbook(self.path)
        self.assertEqual(errors,[])
        upsert_products(self.distributor,products)
        product=Product.objects.get(sku='000007')
        self.assertEqual((product.category,product.group_name,product.brand,product.category_locked),
                         ('Инструменты','Верстаки и комплектующие','Mirka',True))
