import os
import tempfile
import pytest
from models import make_shipment, add_reference, remove_reference
from storage import Registry
from search import multi
from sorting import sort_by_keys


def fresh_reg():
    path = tempfile.mktemp(suffix=".json")
    return Registry(path), path


def cleanup(path):
    if os.path.exists(path):
        os.remove(path)


def test_multi_one_criterion():
    reg, p = fresh_reg()
    try:
        reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
        reg.add(make_shipment(2, "2026-01-02", "ДТ", 2000, "B", "жд", "в пути"))
        assert multi(reg, product="АИ-92") == {1}
        assert multi(reg, product="АИ-92", status="в пути") == set()
        assert multi(reg, product="АИ-92", status=None) == {1}
    finally:
        cleanup(p)


def test_add_reference_twice():
    assert add_reference("products", "Тест-Продукт") is True
    try:
        assert add_reference("products", "Тест-Продукт") is False
    finally:
        remove_reference("products", "Тест-Продукт")


def test_delete_last_id_removes_index_key():
    reg, p = fresh_reg()
    try:
        reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
        reg.delete(1)
        assert "АИ-92" not in reg.by_product
    finally:
        cleanup(p)


def test_sort_two_keys_equal_first():
    reg, p = fresh_reg()
    try:
        reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
        reg.add(make_shipment(2, "2026-01-01", "ДТ", 2000, "B", "жд", "план"))
        assert sort_by_keys(reg, reg.all_ids(), "date", "id") == [1, 2]
    finally:
        cleanup(p)


def test_volume_bounds():
    with pytest.raises(ValueError):
        make_shipment(1, "2026-01-01", "АИ-92", 0, "A", "жд", "план")
    with pytest.raises(ValueError):
        make_shipment(1, "2026-01-01", "АИ-92", 100001, "A", "жд", "план")


def test_make_shipment_after_add_reference():
    add_reference("products", "Тест-Продукт2")
    try:
        rec = make_shipment(1, "2026-01-01", "Тест-Продукт2", 1000, "A", "жд", "план")
        assert rec["product"] == "Тест-Продукт2"
    finally:
        remove_reference("products", "Тест-Продукт2")


def test_edit_reindexes():
    reg, p = fresh_reg()
    try:
        reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
        reg.edit(1, product="ДТ")
        assert "АИ-92" not in reg.by_product
        assert 1 in reg.by_product["ДТ"]
    finally:
        cleanup(p)


def test_by_product_returns_copy():
    reg, p = fresh_reg()
    try:
        reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
        ids = set(reg.by_product["АИ-92"])
        ids.add(99)
        assert 99 not in reg.by_product["АИ-92"]
    finally:
        cleanup(p)


def test_has_references():
    reg, p = fresh_reg()
    try:
        reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
        assert reg.has_references("products", "АИ-92") is True
        assert reg.has_references("products", "ДТ") is False
    finally:
        cleanup(p)


def test_sort_bad_key_raises_before_sort():
    reg, p = fresh_reg()
    try:
        reg.add(make_shipment(1, "2026-01-01", "АИ-92", 1000, "A", "жд", "план"))
        with pytest.raises(ValueError):
            sort_by_keys(reg, reg.all_ids(), "product ")
    finally:
        cleanup(p)


def test_multi_three_criteria():
    reg, p = fresh_reg()
    try:
        reg.add(make_shipment(1, "2026-01-01", "АИ-92", 500, "A", "жд", "план"))
        reg.add(make_shipment(2, "2026-01-02", "АИ-92", 1500, "B", "жд", "план"))
        assert multi(reg, product="АИ-92", status="план", volume_lo=1000) == {2}
    finally:
        cleanup(p)