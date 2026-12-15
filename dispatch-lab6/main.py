"""Консольное меню диспетчерской."""
import argparse
from models import (make_shipment, add_reference, remove_reference,
                    DICTS, PRODUCTS, STATUSES, TRANSPORT)
from storage import Registry
from search import multi
from sorting import sort_ids, sort_by_keys
from report import table, summary, export_summary


def seed(reg):
    demo = [
        ("2026-10-05", "АИ-92", 2400, "НПЗ Омск", "жд", "доставлено"),
        ("2026-11-02", "ДТ", 5100, "Станция Войновка", "жд", "в пути"),
        ("2026-11-18", "АИ-95", 1800, "НПЗ Омск", "авто", "погрузка"),
        ("2026-11-20", "мазут М-100", 7300, "Порт Приморск", "вода", "план"),
        ("2026-11-25", "СУГ", 900, "ГНС Челябинск", "авто", "план"),
    ]
    for date, product, volume, dest, transport, status in demo:
        reg.add(make_shipment(reg.next_id(), date, product, volume,
                              dest, transport, status))


def ask(prompt):
    return input(prompt).strip()


def cmd_add(reg):
    try:
        rec = make_shipment(
            reg.next_id(),
            ask("Дата (ГГГГ-ММ-ДД): "),
            ask(f"Продукт {sorted(PRODUCTS)}: "),
            float(ask("Объём, т: ") or 0),
            ask("Пункт назначения: "),
            ask(f"Транспорт {sorted(TRANSPORT)}: "),
            ask(f"Статус {sorted(STATUSES)}: "),
        )
    except (ValueError, KeyError) as exc:
        print(f"ошибка: {exc}")
        return
    reg.add(rec)
    print(f"добавлено id={rec['id']}")


def cmd_delete(reg):
    try:
        sid = int(ask("ID для удаления: "))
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
    try:
        added = add_reference(name, value)
    except KeyError as exc:
        print(f"ошибка: {exc}")
        return
    print("добавлено" if added else "уже есть")


def cmd_remove_ref(reg):
    """5.2 №1: меню 8 — удаление значения из справочника с проверкой ссылок."""
    name = ask("Справочник (products/statuses/transports): ")
    if name not in DICTS:
        print("нет такого справочника")
        return
    value = ask("Значение: ")
    if reg.has_references(name, value):
        print(f"отказ: на значение {value!r} есть ссылки в записях")
        return
    try:
        ok, reason = remove_reference(name, value)
    except KeyError as exc:
        print(f"ошибка: {exc}")
        return
    print(reason if ok else f"отказ: {reason}")


def cmd_edit(reg):
    """5.2 №2: меню 9 — редактирование записи."""
    try:
        sid = int(ask("ID записи: "))
    except ValueError:
        print("ID - целое число")
        return
    if reg.get(sid) is None:
        print("такого ID нет")
        return
    print("Пустое поле = не менять.")
    fields = {}
    for f in ("date", "product", "volume", "destination", "transport", "status"):
        v = ask(f"{f}: ")
        if v:
            fields[f] = float(v) if f == "volume" else v
    if not fields:
        print("ничего не изменено")
        return
    print("изменено" if reg.edit(sid, **fields) else "не удалось")


def cmd_search(reg):
    print("Пустой критерий = не учитывать.")
    product = ask("Продукт: ") or None
    dest = ask("Пункт назначения (подстрока): ") or None
    status = ask("Статус: ") or None
    d_from = ask("Дата с: ") or None
    d_to = ask("Дата по: ") or None
    try:
        vol_lo = float(ask("Объём от (Enter = без ограничения): ") or 0) or None
        vol_hi = float(ask("Объём до (Enter = без ограничения): ") or 0) or None
    except ValueError:
        print("объём должен быть числом")
        return
    ids = multi(reg, product=product, destination=dest, status=status,
                date_from=d_from, date_to=d_to, volume_lo=vol_lo, volume_hi=vol_hi)
    ids = sort_ids(reg, ids, "date")
    print(table(reg, ids) if ids else "ничего не найдено")
    print(f"записей: {len(ids)}")


def cmd_sort(reg):
    key = ask("Ключ (id/date/product/volume/destination/transport/status) [date]: ") or "date"
    second = ask("Второй ключ (Enter = нет): ") or None
    direction = ask("Направление (asc/desc) [asc]: ") or "asc"
    try:
        ids = sort_by_keys(reg, reg.all_ids(), key,
                           *([] if second is None else [second]),
                           reverse=(direction == "desc"))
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
        print(f" {product:<22} {tons:,.0f}".replace(",", " "))
    print("Объём по статусам, т:")
    for status, tons in sorted(s["volume_by_status"].items()):
        print(f" {status:<12} {tons:,.0f}".replace(",", " "))
    print(f"Уникальных пунктов назначения: {s['unique_destinations']} "
          f"(из {s['shipments']} записей)")


def cmd_export(reg):
    """5.2 №4: экспорт сводки в summary.json."""
    ok, msg = export_summary(reg)
    print(msg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true",
                    help="заполнить демо-набором при старте")
    ap.add_argument("--file", default="shipments.json")
    args = ap.parse_args()

    reg = Registry(args.file)
    if args.demo and not reg.records:
        seed(reg)

    menu = {
        "1": ("Добавить отгрузку", cmd_add),
        "2": ("Удалить по ID", cmd_delete),
        "3": ("Реестр (все, сортировка по дате)", cmd_list_all),
        "4": ("Поиск по критериям", cmd_search),
        "5": ("Сортировка", cmd_sort),
        "6": ("Сводка", cmd_summary),
        "7": ("Пополнить справочник (products/statuses/transports)", cmd_add_ref),
        "8": ("Удалить значение из справочника", cmd_remove_ref),
        "9": ("Редактировать запись", cmd_edit),
        "e": ("Экспорт сводки в summary.json", cmd_export),
        "0": ("Выход", None),
    }
    while True:
        print()
        for k, (label, _) in menu.items():
            print(f" {k}. {label}")
        choice = input("> ").strip()
        if choice == "0":
            break
        _, fn = menu.get(choice, (None, None))
        if fn is None:
            print("нет такой команды")
        else:
            fn(reg)


if __name__ == "__main__":
    main()