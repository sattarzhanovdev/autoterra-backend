"""Human-managed product content and scoped brand selection."""
import json
from io import BytesIO
from uuid import uuid4

from django import forms
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.urls import reverse
from PIL import Image, ImageOps, UnidentifiedImageError

from .models import Product, MAX_PRODUCT_IMAGES, validate_product_images
from .services.catalog_brands import catalog_brands
from .services.product_names import normalize_brand, normalize_product_synonyms


class MultipleImageInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class ProductPhotosField(forms.FileField):
    widget = MultipleImageInput

    def clean(self, data, initial=None):
        if not data:
            return []
        files = data if isinstance(data, (list, tuple)) else [data]
        if len(files) > MAX_PRODUCT_IMAGES:
            raise forms.ValidationError(f"Не более {MAX_PRODUCT_IMAGES} фотографий.")
        prepared = []
        for upload in files:
            upload = super().clean(upload)
            if upload.size > 10 * 1024 * 1024:
                raise forms.ValidationError("Каждый файл должен быть не больше 10 МБ.")
            try:
                with Image.open(upload) as image:
                    if image.format not in {"JPEG", "PNG", "WEBP"}:
                        raise forms.ValidationError("Допустимы только JPG, PNG и WebP.")
                    if image.width * image.height > 40_000_000:
                        raise forms.ValidationError("Размер изображения превышает 40 мегапикселей.")
                    image = ImageOps.exif_transpose(image)
                    image.thumbnail((2400, 2400))
                    image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
                    output = BytesIO()
                    image.save(output, format="WEBP", quality=90)
                    prepared.append(output.getvalue())
            except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
                raise forms.ValidationError("Не удалось прочитать изображение. Загрузите JPG, PNG или WebP.")
        return prepared


class ProductAdminForm(forms.ModelForm):
    category = forms.ChoiceField(label="Категория", choices=())
    group_name = forms.ChoiceField(label="Группа", required=False, choices=(),
        help_text="Группы зависят от выбранной категории. Ручное распределение сохраняется при импорте.")

    class Media:
        js = ("admin/product_sections.js",)

    synonyms = forms.CharField(label="Синонимы", required=False,
        widget=forms.Textarea(attrs={"rows": 3}), help_text="Альтернативные названия через «;»")
    images = forms.CharField(label="Фотографии (ссылки и порядок)", required=False,
        widget=forms.Textarea(attrs={"rows": 5, "cols": 100}),
        help_text="Одна ссылка на строку. Первая — главное фото. Удалите ненужные ссылки или поменяйте строки местами.")
    uploaded_photos = ProductPhotosField(label="Загрузить фотографии", required=False,
        help_text="Можно выбрать несколько JPG, PNG или WebP, до 10 МБ каждый. Файлы добавятся после оставшихся фотографий.")

    class Meta:
        model = Product
        fields = "__all__"
        widgets = {"description": forms.Textarea(attrs={"rows": 14, "cols": 100})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["synonyms"] = "; ".join(self.instance.synonyms or [])
        self.initial["images"] = "\n".join(self.instance.images or [])
        from .services.catalog_section_choices import category_groups
        supplier = self.data.get(self.add_prefix("distributor")) if self.is_bound else self.initial.get("distributor")
        try:
            supplier = int(supplier) if supplier else self.instance.distributor_id
        except (ValueError, TypeError):
            supplier = None
        self.section_groups = category_groups(supplier)
        self.original_section = (self.instance.category, self.instance.group_name)
        old_category, old_group = self.original_section
        # Keep an imported legacy value visible on its own card. It may only be
        # submitted unchanged, rather than offered on all products.
        if old_category:
            self.section_groups.setdefault(old_category, [])
        category = self.data.get(self.add_prefix("category"), "") if self.is_bound else self.initial.get("category", old_category)
        groups = list(self.section_groups.get(category, []))
        if category == old_category and old_group and old_group not in groups:
            groups.append(old_group)
        self.fields["category"].choices = [("", "Выберите категорию")] + [(name, name) for name in self.section_groups]
        self.fields["group_name"].choices = [("", "Выберите группу")] + [(name, name) for name in groups]
        client_groups = {key: list(values) for key, values in self.section_groups.items()}
        if old_category and old_group and old_group not in client_groups[old_category]:
            client_groups[old_category].append(old_group)
        self.fields["group_name"].widget.attrs["data-category-groups"] = json.dumps(client_groups, ensure_ascii=False)

    def clean_synonyms(self):
        return normalize_product_synonyms(self.cleaned_data["synonyms"])

    def clean_images(self):
        raw = self.cleaned_data["images"].strip()
        if raw.startswith("["):
            try:
                urls = json.loads(raw)
            except ValueError:
                raise forms.ValidationError("Укажите ссылки по одной на строку.")
        else:
            urls = [line.strip() for line in raw.splitlines() if line.strip()]
        validate_product_images(urls)
        return urls

    def clean(self):
        data = super().clean()
        category, group = data.get("category"), data.get("group_name")
        if category and group and group not in self.section_groups.get(category, []):
            if (category, group) != self.original_section:
                self.add_error("group_name", "Выберите группу выбранной категории.")
        if len(data.get("images", [])) + len(data.get("uploaded_photos", [])) > MAX_PRODUCT_IMAGES:
            self.add_error("uploaded_photos", f"Всего может быть не более {MAX_PRODUCT_IMAGES} фотографий. Удалите лишние ссылки.")
        return data

    def apply_editorial_changes(self):
        product = self.instance
        if {"category", "group_name"}.intersection(self.changed_data):
            product.category_locked = True
        if "description" in self.changed_data:
            product.description_locked = True
        if "images" in self.changed_data or self.cleaned_data.get("uploaded_photos"):
            product.images_locked = True
        stored = []
        try:
            for content in self.cleaned_data.get("uploaded_photos", []):
                photo_id = uuid4()
                name = default_storage.save(f"product_photos/{photo_id}.webp", ContentFile(content))
                stored.append(name)
                if name != f"product_photos/{photo_id}.webp":
                    raise ValueError("Не удалось сохранить фотографию с уникальным именем")
                url = settings.PRODUCT_PHOTO_BASE_URL.rstrip("/") + reverse("product-photo", args=[photo_id])
                product.images.append(url)
        except Exception:
            for name in stored:
                default_storage.delete(name)
            raise
        return stored


def brand_discount_form(distributor_id):
    labels = catalog_brands(Product.objects.filter(distributor_id=distributor_id, is_active=True)) if distributor_id else []
    choices = [(normalize_brand(label), label) for label in labels]

    class ScopedBrandDiscountForm(forms.ModelForm):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            available = list(choices)
            old = self.instance.brand
            if old and normalize_brand(old) not in dict(available):
                available.append((normalize_brand(old), old + " (нет в активном каталоге)"))
            self.fields["brand"] = forms.ChoiceField(label="Бренд", choices=[("", "Выберите бренд")] + available,
                help_text="Бренды из активного каталога поставщика. Для нового клиента сначала сохраните поставщика.")
            if old:
                self.initial["brand"] = normalize_brand(old)

    return ScopedBrandDiscountForm
