from io import BytesIO
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from uuid import uuid4

from PIL import Image
from django.contrib import admin
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.forms import modelform_factory
from django.forms.models import model_to_dict
from django.test import TestCase, RequestFactory, override_settings

from .models import Product, Distributor, ClientBrandDiscount, AuthToken
from .product_admin_forms import ProductAdminForm, brand_discount_form
from .services.catalog_sync import sync_catalog
from .services.product_import import upsert_products
from .test_bonus_account import _Base


def png(name='photo.png'):
    data = BytesIO()
    Image.new('RGB', (40, 30), 'red').save(data, format='PNG')
    return SimpleUploadedFile(name, data.getvalue(), content_type='image/png')


@override_settings(SECURE_SSL_REDIRECT=False, ELASTICSEARCH_URL='')
class ProductEditorialTests(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.settings_override = override_settings(MEDIA_ROOT=self.tmp.name)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.dist = Distributor.objects.create(name='Test', inn='editorial')
        self.product = Product.objects.create(distributor=self.dist, sku='PHOTO', name='Лента', category='Расходники',
            description='Старое описание', images=['https://supplier.example/watermark.jpg'], price=10, quantity=1)
        self.staff = User.objects.create_superuser('editor', 'editor@example.com', 'password')
        self.client.force_login(self.staff)

    def data(self, **kwargs):
        data = {key: ("" if value is None else value) for key, value in model_to_dict(self.product).items()}
        data['images'] = '\n'.join(self.product.images)
        data['synonyms'] = ''
        data.update(kwargs)
        return data

    def test_real_admin_upload_preview_order_description_and_seo(self):
        url = f'/admin/api/product/{self.product.pk}/change/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'multipart/form-data')
        self.assertContains(response, 'name="uploaded_photos" multiple')
        response = self.client.post(url, self.data(images='', description='Новое описание\nНазначение товара',
            seo_title='Купить ленту Mirka', seo_description='Описание для поиска', uploaded_photos=[png(), png('other.png')], _save='Сохранить'))
        self.assertEqual(response.status_code, 302, getattr(response, 'context', None))
        self.product.refresh_from_db()
        self.assertTrue(self.product.description_locked)
        self.assertTrue(self.product.images_locked)
        self.assertEqual(len(self.product.images), 2)
        for link in self.product.images:
            response = self.client.get(urlsplit(link).path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['Content-Type'], 'image/webp')
            image = Image.open(BytesIO(b''.join(response.streaming_content)))
            self.assertEqual(image.size, (40, 30))
            response.close()
        response = self.client.get('/api/products/', {'search': 'PHOTO'})
        row = response.json()['results'][0]
        self.assertEqual(row['seoTitle'], 'Купить ленту Mirka')
        self.assertEqual(row['seoDescription'], 'Описание для поиска')
        self.assertEqual(row['description'], self.product.description)
        self.assertContains(self.client.get(url), self.product.images[0])
        # Reorder and remove through the same form; first remaining photo becomes main.
        last = self.product.images[-1]
        response = self.client.post(url, self.data(images=last, _save='Сохранить'))
        self.assertEqual(response.status_code, 302)
        self.product.refresh_from_db()
        self.assertEqual(self.product.images, [last])

    def test_validation_does_not_save_fake_images_or_overflow(self):
        data = self.data(description='Не сохранять')
        for files in ([SimpleUploadedFile('fake.jpg', b'not an image', content_type='image/jpeg')], [png()]):
            case = dict(data)
            if len(files[0].read()) > 30:
                case['images'] = '\n'.join(f'https://example.com/{i}.jpg' for i in range(15))
            files[0].seek(0)
            form = ProductAdminForm(case, files={'uploaded_photos': files}, instance=self.product)
            self.assertFalse(form.is_valid())
            self.assertIn('uploaded_photos', form.errors)
        self.product.refresh_from_db()
        self.assertEqual(self.product.description, 'Старое описание')

    def test_unchanged_save_unlock_and_explicit_empty_content(self):
        url = f'/admin/api/product/{self.product.pk}/change/'
        self.assertEqual(self.client.post(url, self.data(_save='Сохранить')).status_code, 302)
        self.product.refresh_from_db()
        self.assertFalse(self.product.description_locked)
        self.assertFalse(self.product.images_locked)
        self.assertEqual(self.client.post(url, self.data(images='', description='', _save='Сохранить')).status_code, 302)
        self.product.refresh_from_db()
        self.assertTrue(self.product.description_locked)
        self.assertTrue(self.product.images_locked)
        self.assertEqual(self.product.images, [])
        self.assertEqual(self.product.description, '')
        self.assertEqual(self.client.post(url, self.data(description_locked=False, images_locked=False, _save='Сохранить')).status_code, 302)
        self.product.refresh_from_db()
        self.assertFalse(self.product.images_locked)
        self.assertFalse(self.product.description_locked)

    def test_upload_requires_admin_permissions_and_unknown_photo_404(self):
        self.client.logout()
        self.assertEqual(self.client.post(f'/admin/api/product/{self.product.pk}/change/', {'uploaded_photos': png()}).status_code, 302)
        self.assertEqual(self.client.get(f'/api/product-photos/{uuid4()}.webp').status_code, 404)

    def test_excel_and_erp_preserve_locks_but_update_price_and_stock(self):
        self.product.description_locked = self.product.images_locked = True
        self.product.save()
        item = {'sku': self.product.sku, 'description': 'ERP', 'images': ['https://erp.example/new.jpg'],
                'quantity': 12, 'price': 99, '_has_price': True, '_has_quantity': True}
        upsert_products(self.dist, [item])
        result = sync_catalog(self.dist, [dict(item, quantity=20, price=101)])
        self.assertFalse(result['errors'])
        self.product.refresh_from_db()
        self.assertEqual(self.product.description, 'Старое описание')
        self.assertEqual(self.product.images, ['https://supplier.example/watermark.jpg'])
        self.assertEqual(self.product.price, 101)
        self.assertEqual(self.product.quantity, 20)
        self.product.description_locked = self.product.images_locked = False
        self.product.save()
        result = sync_catalog(self.dist, [item])
        self.assertFalse(result['errors'])
        self.product.refresh_from_db()
        self.assertEqual(self.product.description, 'ERP')
        self.assertEqual(self.product.images, item['images'])


@override_settings(SECURE_SSL_REDIRECT=False, ELASTICSEARCH_URL='')
class ScopedBrandEditorTests(_Base):
    def test_choices_deduplicate_scope_refresh_and_keep_legacy(self):
        Product.objects.create(distributor=self.distributor, sku='1', brand='Mirka')
        Product.objects.create(distributor=self.distributor, sku='2', brand=' MIRKA ')
        Product.objects.create(distributor=self.distributor, sku='3', brand='Скрытый', is_active=False)
        other = Distributor.objects.create(name='Other', inn='other-editorial')
        Product.objects.create(distributor=other, sku='4', brand='Чужой')
        Form = modelform_factory(ClientBrandDiscount, form=brand_discount_form(self.distributor.pk), fields=('brand','percent'))
        choices = dict(Form().fields['brand'].choices)
        self.assertEqual(list(choices).count('mirka'), 1)
        self.assertNotIn('скрытый', choices)
        self.assertNotIn('чужой', choices)
        bad = Form({'brand':'чужой','percent':'10'})
        self.assertFalse(bad.is_valid())
        legacy = ClientBrandDiscount.objects.create(client=self.client_profile, brand='Legacy', percent=10)
        self.assertIn('legacy', dict(Form(instance=legacy).fields['brand'].choices))
        Product.objects.create(distributor=self.distributor, sku='5', brand='Новый')
        Refreshed = modelform_factory(ClientBrandDiscount, form=brand_discount_form(self.distributor.pk), fields=('brand','percent'))
        self.assertIn('новый', dict(Refreshed().fields['brand'].choices))
        # Actual inline has a select for new rows, and saves normalized values.
        staff = User.objects.create_superuser('brands-admin', 'admin@example.com', 'password')
        request = RequestFactory().get('/')
        request.user = staff
        inline = admin.site._registry[type(self.client_profile)].inlines[-1](type(self.client_profile), admin.site)
        FormSet = inline.get_formset(request, self.client_profile)
        self.assertIn('mirka', dict(FormSet(instance=self.client_profile).empty_form.fields['brand'].choices))
        formset = FormSet(data={'brand_discounts-TOTAL_FORMS':'1','brand_discounts-INITIAL_FORMS':'0',
            'brand_discounts-0-brand':'mirka','brand_discounts-0-percent':'12'}, instance=self.client_profile)
        self.assertTrue(formset.is_valid(), formset.errors)
        formset.save()
        self.assertTrue(ClientBrandDiscount.objects.filter(client=self.client_profile, brand='mirka', percent=12).exists())

    def test_mobile_stock_upload_also_preserves_manual_content(self):
        self.product.description = 'Ручное описание'
        self.product.images = ['https://own.example/photo.jpg']
        self.product.description_locked = self.product.images_locked = True
        self.product.save()
        user = User.objects.create_user('erp-editor')
        user.profile.role = 'distributor'
        user.profile.save()
        self.distributor.user = user
        self.distributor.save()
        token = AuthToken.objects.create(user=user, key='editor-sync')
        response = self.http.post('/api/distributor/stock/upload/', {'items':[{'sku':self.product.sku,
            'description':'Из импорта','images':['https://erp.example/photo.jpg'],'quantity':32,'price':'800'}]},
            content_type='application/json', HTTP_AUTHORIZATION='Bearer '+token.key)
        self.assertEqual(response.status_code, 200, response.content)
        self.product.refresh_from_db()
        self.assertEqual(self.product.description, 'Ручное описание')
        self.assertEqual(self.product.images, ['https://own.example/photo.jpg'])
        self.assertEqual(self.product.price, 800)
        self.assertEqual(self.product.quantity, 32)
