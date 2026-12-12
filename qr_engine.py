"""QR detection helpers for StockScan.

Reads one or many QR codes from a single photo with OpenCV.
It also builds demo shelf photos plus printable stock labels.
"""

import cv2
import numpy as np


def parse_payload(data):
    """Turn a raw QR payload into friendly stock fields.

    Stock labels made by this app look like:
        ITEM:SKU-001|Notebook|Qty:24
    Any other QR content still works. It is shown as plain text.
    """
    text = (data or "").strip()
    if text.upper().startswith("ITEM:"):
        parts = text[5:].split("|")
        sku = parts[0].strip() if parts else ""
        name = parts[1].strip() if len(parts) > 1 else "Stock item"
        qty = ""
        if len(parts) > 2:
            qty = parts[2].replace("Qty:", "").replace("qty:", "").strip()
        return {"sku": sku, "name": name, "qty": qty, "kind": "stock"}
    kind = "link" if text.lower().startswith(("http://", "https://")) else "text"
    return {"sku": "", "name": text, "qty": "", "kind": kind}


def decode_qr_codes(image):
    """Find every readable QR code in an OpenCV image.

    Returns a list of dicts with the decoded text plus the four
    corner points of each code. Unreadable codes are skipped.
    """
    detector = cv2.QRCodeDetector()
    results = []

    ok, decoded, points, _ = detector.detectAndDecodeMulti(image)
    if ok and points is not None:
        for text, quad in zip(decoded, points):
            if text and text.strip():
                results.append(
                    {"data": text.strip(), "points": quad.reshape(-1, 2).tolist()}
                )

    if not results:
        text, quad, _ = detector.detectAndDecode(image)
        if text and text.strip() and quad is not None:
            results.append(
                {"data": text.strip(), "points": quad.reshape(-1, 2).tolist()}
            )

    # Drop exact duplicates while keeping the first sighting.
    seen = set()
    unique = []
    for item in results:
        key = (item["data"], tuple(tuple(p) for p in item["points"]))
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def annotate(image, results):
    """Draw numbered boxes around every code that was read."""
    canvas = image.copy()
    for index, item in enumerate(results, start=1):
        pts = np.array(item["points"], dtype=np.int32).reshape(-1, 1, 2)
        cv2.polylines(canvas, [pts], True, (20, 184, 166), 4)
        x, y = pts.reshape(-1, 2)[0]
        label = str(index)
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.9, 2)
        top = max(0, int(y) - th - 14)
        cv2.rectangle(
            canvas,
            (int(x), top),
            (int(x) + tw + 18, top + th + 14),
            (20, 184, 166),
            -1,
        )
        cv2.putText(
            canvas,
            label,
            (int(x) + 9, top + th + 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
    return canvas


def _qr_image(payload, scale=7):
    encoder = cv2.QRCodeEncoder_create()
    code = encoder.encode(payload)
    big = cv2.resize(
        code, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST
    )
    return cv2.cvtColor(big, cv2.COLOR_GRAY2BGR)


def make_label(sku, name, qty):
    """Build a printable PNG stock label with a QR code."""
    payload = f"ITEM:{sku}|{name}|Qty:{qty}"
    code = _qr_image(payload, scale=8)
    label = np.full((code.shape[0] + 150, code.shape[1] + 80, 3), 255, np.uint8)
    label[30 : 30 + code.shape[0], 40 : 40 + code.shape[1]] = code
    cv2.putText(
        label, name[:28], (40, code.shape[0] + 78),
        cv2.FONT_HERSHEY_SIMPLEX, 0.85, (15, 23, 42), 2, cv2.LINE_AA,
    )
    cv2.putText(
        label, f"{sku}   Qty {qty}", (40, code.shape[0] + 118),
        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (71, 85, 105), 2, cv2.LINE_AA,
    )
    ok, buffer = cv2.imencode(".png", label)
    if not ok:
        raise ValueError("Could not build the label image.")
    return buffer.tobytes()


def make_demo_shelf():
    """Build a synthetic shelf photo with three stock labels."""
    shelf = np.zeros((560, 1180, 3), np.uint8)
    shelf[:] = (38, 32, 28)
    cv2.rectangle(shelf, (0, 430), (1180, 560), (58, 48, 40), -1)
    cv2.rectangle(shelf, (0, 420), (1180, 438), (92, 74, 54), -1)

    items = [
        ("ITEM:SKU-101|Notebook A5|Qty:24", "Notebook A5", (70, 90)),
        ("ITEM:SKU-204|Ball Pen Blue|Qty:120", "Ball Pen Blue", (450, 90)),
        ("ITEM:SKU-317|USB Cable 1m|Qty:48", "USB Cable 1m", (830, 90)),
    ]
    for payload, name, (x, y) in items:
        cv2.rectangle(shelf, (x - 24, y - 34), (x + 268, y + 316), (245, 245, 240), -1)
        code = _qr_image(payload, scale=7)
        shelf[y : y + code.shape[0], x : x + code.shape[1]] = code
        cv2.putText(
            shelf, name, (x, y + code.shape[0] + 42),
            cv2.FONT_HERSHEY_SIMPLEX, 0.72, (30, 30, 30), 2, cv2.LINE_AA,
        )
    ok, buffer = cv2.imencode(".png", shelf)
    if not ok:
        raise ValueError("Could not build the demo image.")
    return buffer.tobytes()


def scan_image_bytes(raw):
    """Decode an uploaded photo. Returns (results, annotated_png_bytes)."""
    array = np.frombuffer(raw, np.uint8)
    image = cv2.imdecode(array, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("That file could not be read as an image.")
    results = decode_qr_codes(image)
    for item in results:
        item.update(parse_payload(item["data"]))
    marked = annotate(image, results)
    ok, buffer = cv2.imencode(".png", marked)
    if not ok:
        raise ValueError("Could not prepare the marked photo.")
    return results, buffer.tobytes()
