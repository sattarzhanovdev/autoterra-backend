"""Map reviewed sections and keep aerosol/general enamels separate from basecoat."""
import json
from pathlib import Path
from openpyxl import load_workbook
from .product_import import _identifier

SECTIONS = {
    'Абразивы': {name: 'Абразивы' for name in (
        'Листы, полосы, рулоны и ленты', 'Нетканые материалы и губки', 'Отрезные и зачистные диски',
        'Прочие абразивные материалы', 'Шлифовальные круги и диски', 'Щётки и крацовки')},
    'Инструменты': {name: 'Инструменты' for name in (
        'Диагностика и измерение', 'Запчасти и оснастка инструмента', 'Ключи, головки и оснастка',
        'Краскопульты и комплектующие', 'Малярный инструмент', 'Отвёртки и ручной инструмент',
        'Пистолеты и дозаторы', 'Пневмоинструмент и соединения', 'Прочий инструмент и оснастка',
        'Сварочное оборудование и оснастка', 'Съёмники и специнструмент', 'Шлифовальные блоки и оснастка',
        'Шлифовальные и полировальные машины')},
    'Оборудование и мебель': {name: 'Инструменты' for name in (
        'Верстаки и комплектующие', 'Компрессоры и оборудование', 'Оборудование для автосервиса',
        'Тележки инструментальные', 'Шкафы и стеллажи')},
    'Автохимия и защита кузова': {
        'Антикоры и антигравий': 'Антикоры', 'Клеи и герметики': 'Герметики', 'Очистители и смазки': 'Расходники'},
    'Полировка и детейлинг': {
        'Полировальные круги и насадки': 'Абразивы', 'Полировальные пасты и составы': 'Расходники'},
    'Расходные материалы': {name: 'Расходники' for name in (
        'Ёмкости, фильтры и салфетки', 'Крепёж и метизы', 'Маскировка и укрытие', 'Материалы для ремонта кузова',
        'Материалы для цветоподбора', 'Прочие расходные материалы', 'Средства индивидуальной защиты',
        'Фильтры и прочие расходники')},
    'Лакокрасочные материалы': {
        'Грунтовки': 'Грунтовки', 'Добавки и вспомогательные составы': 'Расходники',
        'Колеровочные компоненты': 'Краски базовые', 'Краски 2К': 'Краски 2K',
        'Краски аэрозольные': 'Краски аэрозольные', 'Краски базовые': 'Краски базовые',
        'Лаки': 'Лаки', 'Отвердители': 'Отвердители', 'Прочие эмали и краски': 'Прочие эмали и краски',
        'Растворители и обезжириватели': 'Растворители', 'Шпатлёвки': 'Шпатлёвки'},
}


def read_audited_sections(distributor_id):
    """Exact, versioned classifications reviewed against the December export.

    This deliberately does not infer product types from keywords at runtime.
    Names are included so the repair can reject reused IDs or article codes.
    """
    path = Path(__file__).resolve().parent.parent / 'data' / 'autoterra_classification_20261208.json'
    profile = json.loads(path.read_text(encoding='utf-8'))
    if distributor_id != profile['distributor_id']:
        raise ValueError('Проверенное распределение предназначено только для дистрибьютора 8.')
    result = {}
    seen_ids = set()
    valid = {(category, group) for groups in SECTIONS.values() for group, category in groups.items()}
    for pk, sku, name, category, group in profile['products']:
        if not isinstance(pk, int) or not sku or not name or sku in result or pk in seen_ids or (category, group) not in valid:
            raise ValueError('Некорректная или повторная запись в проверенном распределении.')
        seen_ids.add(pk)
        accepted_names = profile.get('accepted_names', {}).get(sku, [])
        if not isinstance(accepted_names, list) or any(not isinstance(n, str) or not n.strip() for n in accepted_names):
            raise ValueError('Некорректные подтверждённые наименования товара.')
        result[sku] = {'id': pk, 'name': name, 'category': category, 'group_name': group,
                       'accepted_names': accepted_names}
    if len(result) != profile['reviewed_count']:
        raise ValueError('Количество записей в проверенном распределении не совпало.')
    return result


def read_reviewed_sections(path, distributor_id):
    """Fail on ambiguous codes, invalid sections or cross-distributor rows."""
    workbook = load_workbook(path, data_only=True)
    try:
        if 'Каталог' not in workbook.sheetnames:
            raise ValueError('Нужен лист «Каталог».')
        sheet = workbook['Каталог']
        header = [str(cell.value or '').strip() for cell in sheet[1]]
        required = ('id', 'distributor_id', 'Артикул', 'Наименование', 'Раздел', 'Подкатегория')
        if not set(required).issubset(header):
            raise ValueError('В листе Каталог отсутствуют обязательные колонки: ' + ', '.join(required))
        indices = {name: header.index(name) for name in required}
        result = {}
        for number, cells in enumerate(sheet.iter_rows(min_row=2), 2):
            if not any(cell.value is not None for cell in cells):
                continue
            def text(name):
                cell = cells[indices[name]]
                if cell.data_type in ('e', 'f'):
                    raise ValueError(f'Строка {number}: ошибка или формула в поле {name}.')
                return str(cell.value or '').strip()
            if text('distributor_id') != str(distributor_id):
                raise ValueError(f'Строка {number}: другой дистрибьютор.')
            sku = _identifier(cells[indices['Артикул']])
            section, subgroup = text('Раздел'), text('Подкатегория')
            category = SECTIONS.get(section, {}).get(subgroup)
            if not sku or sku in result or not text('id').isdigit() or not category:
                raise ValueError(f'Строка {number}: пустой/повторный код или неизвестная группа: {section} / {subgroup}.')
            result[sku] = {'id': int(text('id')), 'name': text('Наименование'), 'category': category,
                           'group_name': subgroup, 'source_section': section, 'row': number}
        if not result:
            raise ValueError('Лист Каталог пуст.')
        return result
    finally:
        workbook.close()
