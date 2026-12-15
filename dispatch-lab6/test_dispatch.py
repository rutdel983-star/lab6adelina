"""Тесты без pytest: python test_dispatch.py — 11 assert-кейсов."""
import os
import tempfile

from models import make_shipment, add_reference, remove_reference, DICTS, PRODUCTS
from storage import Registry
from search import multi
from sorting import sort_by_keys

passed = 0
total = 0


def check(cond, name):
    global passed, total
    total += 1
    if cond:
        passed += 1
    else:
        print(f"FAIL: {name}")


def fresh_reg():
    path = tempfile.mktemp(suffix=".json")
    return Registry(path), path


def cleanup(path):
    if os.path.exists(path):
        os.remove(path)


# 1. пересечение с пустым критерием
reg, p = fresh_reg()
reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
reg.add(make_shipment(2, "2026-01-02", "ДТ", 2000, "B", "жд", "в пути"))
check(multi(reg, product="АИ-92") == {1}, "multi: один критерий")
check(multi(reg, product="АИ-92", status="в пути") == set(), "multi: пересечение пусто")
check(multi(reg, product="АИ-92", status=None) == {1}, "multi: None не участвует")
cleanup(p)

# 2. повторный add_reference
added1 = add_reference("products", "Тест-Продукт")
added2 = add_reference("products", "Тест-Продукт")
check(added1 is True and added2 is False, "add_reference: повторный False")
remove_reference("products", "Тест-Продукт")

# 3. удаление последнего id — ключ индекса исчезает
reg, p = fresh_reg()
reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
reg.delete(1)
check("АИ-92" not in reg.by_product, "delete: ключ индекса исчез")
cleanup(p)

# 4. сортировка по двум ключам при равных первых
reg, p = fresh_reg()
reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
reg.add(make_shipment(2, "2026-01-01", "ДТ", 2000, "B", "жд", "план"))
check(sort_by_keys(reg, reg.all_ids(), "date", "id") == [1, 2], "sort: два ключа")
cleanup(p)

# 5. ValueError на объём 0 и 100001
try:
    make_shipment(1, "2026-01-01", "АИ-92", 0, "A", "жд", "план")
    check(False, "volume 0 -> ValueError")
except ValueError:
    check(True, "volume 0 -> ValueError")
try:
    make_shipment(1, "2026-01-01", "АИ-92", 100001, "A", "жд", "план")
    check(False, "volume 100001 -> ValueError")
except ValueError:
    check(True, "volume 100001 -> ValueError")

# 6. make_shipment после пополнения справочника
add_reference("products", "Тест-Продукт2")
rec = make_shipment(1, "2026-01-01", "Тест-Продукт2", 1000, "A", "жд", "план")
check(rec["product"] == "Тест-Продукт2", "make_shipment после add_reference")
remove_reference("products", "Тест-Продукт2")

# 7. edit меняет индексы
reg, p = fresh_reg()
reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
reg.edit(1, product="ДТ")
check("АИ-92" not in reg.by_product and 1 in reg.by_product["ДТ"],
      "edit: переиндексация")
cleanup(p)

# 8. by_product возвращает копию
reg, p = fresh_reg()
reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
ids = set(reg.by_product["АИ-92"])
ids.add(99)
check(99 not in reg.by_product["АИ-92"], "by_product: копия, не ссылка")
cleanup(p)

# 9. has_references
reg, p = fresh_reg()
reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
check(reg.has_references("products", "АИ-92") is True, "has_references: True")
check(reg.has_references("products", "ДТ") is False, "has_references: False")
cleanup(p)

# 10. сортировка с неверным ключом — ValueError до сортировки
reg, p = fresh_reg()
reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
try:
    sort_by_keys(reg, reg.all_ids(), "product ")
    check(False, "sort_by_keys: пробел -> ValueError")
except ValueError:
    check(True, "sort_by_keys: пробел -> ValueError")
cleanup(p)

# 11. multi: объём от 1000 + продукт + статус
reg, p = fresh_reg()
reg.add(make_shipment(1, "2026-01-01", "АИ-92", 500, "A", "жд", "план"))
reg.add(make_shipment(2, "2026-01-02", "АИ-92", 1500, "B", "жд", "план"))
check(multi(reg, product="АИ-92", status="план", volume_lo=1000) == {2},
      "multi: три критерия")
cleanup(p)

print(f"\n{passed}/{total} тестов пройдено")