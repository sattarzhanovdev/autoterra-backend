from django.contrib.auth.models import User
from django.forms.models import model_to_dict
from django.test import TestCase, override_settings

from .models import Distributor, Product
from .product_admin_forms import ProductAdminForm
from .services.catalog_sync import sync_catalog


@override_settings(SECURE_SSL_REDIRECT=False, ELASTICSEARCH_URL='')
class CatalogSectionEditorTests(TestCase):
    def setUp(self):
        self.dist = Distributor.objects.create(name='Sections', inn='section-editor')
        self.product = Product.objects.create(distributor=self.dist, sku='SECT', name='Герметик',
            category='Герметики', group_name='Клеи и герметики', price=100, quantity=10)
        self.user = User.objects.create_superuser('section-editor', 'test@example.com', 'password')
        self.client.force_login(self.user)

    def data(self, **kwargs):
        self.product.refresh_from_db()
        result = {key: '' if value is None else value for key, value in model_to_dict(self.product).items()}
        result.update(images='\n'.join(self.product.images), synonyms='')
        result.update(kwargs)
        return result

    def test_admin_renders_selects_with_dependent_script_and_current_selection(self):
        response = self.client.get(f'/admin/api/product/{self.product.pk}/change/')
        self.assertContains(response, '<select name="category"')
        self.assertContains(response, '<select name="group_name"')
        self.assertContains(response, 'admin/product_sections.js')
        form = response.context['adminform'].form
        self.assertEqual(form['category'].value(), 'Герметики')
        self.assertEqual(form['group_name'].value(), 'Клеи и герметики')
        self.assertNotIn('Тележки инструментальные', dict(form.fields['group_name'].choices))

    def test_manual_move_locks_category_and_survives_import(self):
        response = self.client.post(f'/admin/api/product/{self.product.pk}/change/', self.data(
            category='Инструменты', group_name='Тележки инструментальные', _save='Сохранить'))
        self.assertEqual(response.status_code, 302)
        self.product.refresh_from_db()
        self.assertEqual(self.product.category, 'Инструменты')
        self.assertEqual(self.product.group_name, 'Тележки инструментальные')
        self.assertTrue(self.product.category_locked)
        result = sync_catalog(self.dist, [{'sku':'SECT','category':'Краски базовые','group_name':'001.Краски','price':500}])
        self.assertFalse(result['errors'])
        self.product.refresh_from_db()
        self.assertEqual(self.product.category, 'Инструменты')
        self.assertEqual(self.product.group_name, 'Тележки инструментальные')
        self.assertEqual(self.product.price, 500)

    def test_unknown_category_or_wrong_group_cannot_be_posted(self):
        for category, group in [('Герметики','Тележки инструментальные'),('Ошибочный раздел','Клеи и герметики')]:
            form = ProductAdminForm(self.data(category=category, group_name=group), instance=self.product)
            self.assertFalse(form.is_valid())
        self.product.refresh_from_db()
        self.assertEqual(self.product.category, 'Герметики')

    def test_unreviewed_import_values_do_not_pollute_other_cards(self):
        Product.objects.create(distributor=self.dist, sku='bad', category='Герметики', group_name='001.Краски')
        form = ProductAdminForm(instance=self.product)
        self.assertNotIn('001.Краски', dict(form.fields['group_name'].choices))

    def test_legacy_card_saves_unchanged_without_losing_content(self):
        self.product.category = 'Старый раздел'
        self.product.group_name = 'Старая группа'
        self.product.save()
        form = ProductAdminForm(self.data(description='Ручное описание'), instance=self.product)
        self.assertTrue(form.is_valid(), form.errors)
        obj = form.save(commit=False)
        form.apply_editorial_changes()
        obj.save()
        self.assertEqual(obj.category, 'Старый раздел')
        self.assertEqual(obj.group_name, 'Старая группа')
        self.assertFalse(obj.category_locked)

    def test_supplier_custom_reviewed_sections_are_scoped(self):
        Product.objects.create(distributor=self.dist, sku='own', category='Свой раздел', group_name='Своя группа', category_locked=True)
        other = Distributor.objects.create(name='Other', inn='section-other')
        Product.objects.create(distributor=other, sku='foreign', category='Чужой раздел', group_name='Чужая группа', category_locked=True)
        form = ProductAdminForm(instance=self.product)
        self.assertIn('Свой раздел', dict(form.fields['category'].choices))
        self.assertNotIn('Чужой раздел', dict(form.fields['category'].choices))
