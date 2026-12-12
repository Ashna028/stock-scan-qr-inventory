import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from qr_engine import make_demo_shelf, make_label, parse_payload, scan_image_bytes


def test_demo_shelf_reads_three_labels():
    results, marked = scan_image_bytes(make_demo_shelf())
    assert len(results) == 3
    skus = sorted(r["sku"] for r in results)
    assert skus == ["SKU-101", "SKU-204", "SKU-317"]
    assert marked[:4] == b"\x89PNG"


def test_label_round_trip():
    results, _ = scan_image_bytes(make_label("SKU-999", "Test Item", "7"))
    assert len(results) == 1
    assert results[0]["sku"] == "SKU-999"
    assert results[0]["name"] == "Test Item"
    assert results[0]["qty"] == "7"


def test_parse_payload_kinds():
    assert parse_payload("https://example.com")["kind"] == "link"
    assert parse_payload("hello shelf")["kind"] == "text"
    stock = parse_payload("ITEM:SKU-1|Pen|Qty:5")
    assert stock == {"sku": "SKU-1", "name": "Pen", "qty": "5", "kind": "stock"}


def test_bad_bytes_rejected():
    try:
        scan_image_bytes(b"not an image")
    except ValueError:
        return
    raise AssertionError("bad bytes should raise ValueError")
