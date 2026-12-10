document.addEventListener('DOMContentLoaded', function () {
    const category = document.getElementById('id_category');
    const group = document.getElementById('id_group_name');
    if (!category || !group || !group.dataset.categoryGroups) return;
    const groups = JSON.parse(group.dataset.categoryGroups);
    category.addEventListener('change', function () {
        const previous = group.value;
        group.replaceChildren(new Option('Выберите группу', ''));
        for (const name of groups[category.value] || []) group.add(new Option(name, name));
        if ((groups[category.value] || []).includes(previous)) group.value = previous;
        group.dispatchEvent(new Event('change', {bubbles: true}));
    });
});
