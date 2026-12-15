"""Реестр отгрузок: словарь записей + словари-индексы."""
import json
import os


class Registry:
    def __init__(self, path="shipments.json"):
        self.path = path
        self.records = {}
        self.by_product = {}
        self.by_destination = {}
        self.by_status = {}
        self.load()

    def _index_add(self, rec):
        for index, field in ((self.by_product, "product"),
                             (self.by_destination, "destination"),
                             (self.by_status, "status")):
            index.setdefault(rec[field], set()).add(rec["id"])

    def _index_remove(self, rec):
        for index, field in ((self.by_product, "product"),
                             (self.by_destination, "destination"),
                             (self.by_status, "status")):
            ids = index.get(rec[field])
            if ids is not None:
                ids.discard(rec["id"])
                if not ids:
                    del index[rec[field]]

    def _rebuild_indexes(self):
        self.by_product.clear()
        self.by_destination.clear()
        self.by_status.clear()
        for rec in self.records.values():
            self._index_add(rec)

    def load(self):
        if not os.path.exists(self.path):
            return
        with open(self.path, encoding="utf-8") as fh:
            raw = json.load(fh)
        self.records = {int(k): v for k, v in raw.items()}
        self._rebuild_indexes()

    def save(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self.records, fh, ensure_ascii=False, indent=2)

    def next_id(self):
        return max(self.records, default=0) + 1

    def add(self, rec):
        self.records[rec["id"]] = rec
        self._index_add(rec)
        self.save()

    def delete(self, shipment_id):
        rec = self.records.pop(shipment_id, None)
        if rec is not None:
            self._index_remove(rec)
            self.save()
        return rec is not None

    def get(self, shipment_id):
        return self.records.get(shipment_id)

    def all_ids(self):
        return set(self.records)

    # --- 5.2 №2: редактирование записи ----------------------------
    def edit(self, shipment_id, **fields):
        """Смена индексированного поля — _index_remove старых,
        _index_add новых, затем save. Возвращает True/False."""
        rec = self.records.get(shipment_id)
        if rec is None:
            return False
        old = dict(rec)
        rec.update(fields)
        # переиндексация только если менялись индексируемые поля
        if any(f in fields for f in ("product", "destination", "status")):
            self._index_remove(old)
            self._index_add(rec)
        self.save()
        return True

    # --- 5.2 №1: проверка ссылок на значение справочника ----------
    def has_references(self, name, value):
        """Есть ли записи, ссылающиеся на value в справочнике name."""
        if name == "products":
            return bool(self.by_product.get(value))
        if name == "statuses":
            return bool(self.by_status.get(value))
        if name == "destinations":
            return bool(self.by_destination.get(value))
        if name == "transports":
            return any(r["transport"] == value for r in self.records.values())
        return False