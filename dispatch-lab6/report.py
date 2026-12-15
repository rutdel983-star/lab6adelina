"""Реестр (таблица) и сводка по отгрузкам."""
import json
from collections import defaultdict


def table(reg, ids, widths=(6, 12, 22, 10, 26, 9, 12)):
    head = ["ID", "Дата", "Продукт", "т", "Пункт назначения", "Трансп.", "Статус"]
    lines = [" | ".join(h.ljust(w) for h, w in zip(head, widths))]
    for sid in ids:
        r = reg.records[sid]
        row = [str(r[f]) for f in ("id", "date", "product", "volume",
                                   "destination", "transport", "status")]
        lines.append(" | ".join(v.ljust(w)[:w] for v, w in zip(row, widths)))
    return "\n".join(lines)


def summary(reg, ids):
    by_product = defaultdict(float)
    by_status = defaultdict(float)
    destinations = set()
    for sid in ids:
        r = reg.records[sid]
        by_product[r["product"]] += r["volume"]
        by_status[r["status"]] += r["volume"]
        destinations.add(r["destination"])
    return {
        "volume_by_product": dict(by_product),
        "volume_by_status": dict(by_status),
        "unique_destinations": len(destinations),
        "shipments": len(ids),
    }


def export_summary(reg, path="summary.json"):
    """5.2 №4: экспорт сводки. При пустом реестре — отказ, не пустой файл."""
    ids = reg.all_ids()
    if not ids:
        return False, "реестр пуст — экспорт отменён"
    s = summary(reg, ids)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(s, fh, ensure_ascii=False, indent=2)
    return True, f"сводка сохранена в {path}"