import argparse
from models import make_shipment, add_reference, DICTS, PRODUCTS, STATUSES, TRANSPORT
from storage import Registry
from search import multi
from sorting import sort_ids, sort_by_keys
from report import table, summary

def seed(reg):
    demo = [
        ("2026-10-05", "АИ-92", 2400, "НПЗ Омск", "жд", "доставлено"),
        ("2026-11-02", "ДТ", 5100, "Станция Войновка", "жд", "в пути"),
        ("2026-11-18", "АИ-95", 1800, "НПЗ Омск", "авто", "погрузка"),
        ("2026-11-20", "мазут М-100", 7300, "Порт Приморск", "вода", "план"),
        ("2026-11-25", "СУГ", 900, "ГНС Челябинск", "авто", "план"),
    ]
    for d, p, v, dest, tr, st in demo:
        reg.add(make_shipment(reg.next_id(), d, p, v, dest, tr, st))

def ask(prompt): return input(prompt).strip()

def cmd_add(reg):
    try:
        rec = make_shipment(reg.next_id(), ask("Дата (ГГГГ-ММ-ДД): "), ask(f"Продукт: "), float(ask("Объём, т: ") or 0),
                            ask("Пункт назначения: "), ask(f"Транспорт: "), ask(f"Статус: "))
    except (ValueError, KeyError) as exc:
        print(f"ошибка: {exc}")
        return
    reg.add(rec)
    print(f"добавлено id={rec['id']}")

def cmd_delete(reg):
    try: sid = int(ask("ID для удаления: "))
    except ValueError:
        print("ID - целое число")
        return
    print("удалено" if reg.delete(sid) else "такого ID нет")

def cmd_list_all(reg):
    ids = sort_ids(reg, reg.all_ids(), "date")
    print(table(reg, ids) if ids else "реестр пуст")
    print(f"записей: {len(ids)}")

def cmd_add_ref(reg):
    name = ask("Справочник (products/statuses/transports): ")
    if name not in DICTS:
        print("нет такого справочника")
        return
    value = ask("Значение: ")
    try: added = add_reference(name, value)
    except KeyError as exc:
        print(f"ошибка: {exc}")
        return
    print("добавлено" if added else "уже есть")

def cmd_search(reg):
    print("Пустой критерий = не учитывать.")
    p = ask("Продукт: ") or None
    d = ask("Пункт назначения: ") or None
    s = ask("Статус: ") or None
    df = ask("Дата с: ") or None
    dt = ask("Дата по: ") or None
    try:
        vlo = float(ask("Объём от: ") or 0) or None
        vhi = float(ask("Объём до: ") or 0) or None
    except ValueError:
        print("Объём должен быть числом")
        return
    ids = multi(reg, product=p, destination=d, status=s, date_from=df, date_to=dt, volume_lo=vlo, volume_hi=vhi)
    ids = sort_ids(reg, ids, "date")
    print(table(reg, ids) if ids else "ничего не найдено")
    print(f"записей: {len(ids)}")

def cmd_sort(reg):
    key = ask("Ключ (id/date/product/volume/destination/transport/status) [date]: ") or "date"
    second = ask("Второй ключ (Enter = нет): ") or None
    direction = ask("Направление (asc/desc) [asc]: ") or "asc"
    try: ids = sort_by_keys(reg, reg.all_ids(), key, *([] if second is None else [second]), reverse=(direction == "desc"))
    except ValueError as exc:
        print(exc)
        return
    print(table(reg, ids))

def cmd_summary(reg):
    ids = reg.all_ids()
    if not ids:
        print("реестр пуст")
        return
    s = summary(reg, ids)
    print("Объём по продуктам, т:")
    for product, tons in sorted(s["volume_by_product"].items()):
        print(f"  {product:<22} {tons:.0f}")
    print("Объём по статусам, т:")
    for status, tons in sorted(s["volume_by_status"].items()):
        print(f"  {status:<12} {tons:.0f}")
    print(f"Уникальных пунктов назначения: {s['unique_destinations']} (из {s['shipments']} записей)")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--file", default="shipments.json")
    args = ap.parse_args()
    reg = Registry(args.file)
    if args.demo and not reg.records:
        seed(reg)
    menu = {
        "1": ("Добавить отгрузку", cmd_add), "2": ("Удалить по ID", cmd_delete),
        "3": ("Реестр (все, сортировка по дате)", cmd_list_all), "4": ("Поиск по критериям", cmd_search),
        "5": ("Сортировка", cmd_sort), "6": ("Сводка", cmd_summary),
        "7": ("Пополнить справочник", cmd_add_ref), "0": ("Выход", None),
    }
    while True:
        print()
        for k, (label, _) in menu.items():
            print(f"  {k}. {label}")
        choice = input("\\> ").strip()
        if choice == "0": break
        _, fn = menu.get(choice, (None, None))
        if fn is None: print("нет такой команды")
        else: fn(reg)

if __name__ == "__main__":
    main()