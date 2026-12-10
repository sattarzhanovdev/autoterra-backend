"""Selectable site categories and reviewed groups, scoped to one supplier."""
from .catalog_sections import SECTIONS


def category_groups(distributor_id=None):
    from api.models import Product
    result = {}
    for groups in SECTIONS.values():
        for group, category in groups.items():
            result.setdefault(category, set()).add(group)
    if distributor_id:
        for category, group in Product.objects.filter(distributor_id=distributor_id, category_locked=True).values_list('category', 'group_name').distinct():
            if category.strip():
                result.setdefault(category, set())
                if group.strip():
                    result[category].add(group)
    return {category: sorted(groups, key=str.casefold) for category, groups in sorted(result.items(), key=lambda item: item[0].casefold())}
