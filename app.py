"""StockScan - QR inventory scanner.

Upload one shelf photo. StockScan reads every QR label in it,
logs the stock to SQLite, then lets you export the list as CSV.
It can also print fresh QR labels for new stock.
"""

import base64
import csv
import io
import os
import sqlite3
from datetime import datetime

from flask import Flask, Response, jsonify, render_template, request, send_file

from qr_engine import make_demo_shelf, make_label, scan_image_bytes

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "stock.db")
ALLOWED = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS scans (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               sku TEXT, name TEXT, qty TEXT, raw TEXT,
               scanned_at TEXT
           )"""
    )
    return conn


def log_results(results):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with db() as conn:
        for item in results:
            conn.execute(
                "INSERT INTO scans (sku, name, qty, raw, scanned_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (item["sku"], item["name"], item["qty"], item["data"], now),
            )


def scan_response(raw):
    results, marked = scan_image_bytes(raw)
    log_results(results)
    return jsonify(
        {
            "count": len(results),
            "items": [
                {
                    "sku": r["sku"],
                    "name": r["name"],
                    "qty": r["qty"],
                    "kind": r["kind"],
                    "data": r["data"],
                }
                for r in results
            ],
            "image": "data:image/png;base64,"
            + base64.b64encode(marked).decode("ascii"),
        }
    )


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/scan", methods=["POST"])
def scan():
    upload = request.files.get("photo")
    if upload is None or not upload.filename:
        return jsonify({"error": "Please choose a photo first."}), 400
    ext = os.path.splitext(upload.filename)[1].lower()
    if ext not in ALLOWED:
        return jsonify({"error": "Please upload a JPG or PNG photo."}), 400
    try:
        return scan_response(upload.read())
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/demo", methods=["POST"])
def demo():
    try:
        return scan_response(make_demo_shelf())
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/label", methods=["POST"])
def label():
    sku = (request.form.get("sku") or "").strip()
    name = (request.form.get("name") or "").strip()
    qty = (request.form.get("qty") or "").strip()
    if not sku or not name or not qty:
        return jsonify({"error": "Fill in SKU, item name plus quantity."}), 400
    png = make_label(sku, name, qty)
    return send_file(
        io.BytesIO(png),
        mimetype="image/png",
        as_attachment=True,
        download_name=f"label-{sku}.png",
    )


@app.route("/history")
def history():
    with db() as conn:
        rows = conn.execute(
            "SELECT sku, name, qty, raw, scanned_at FROM scans"
            " ORDER BY id DESC LIMIT 100"
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM scans").fetchone()[0]
        unique = conn.execute(
            "SELECT COUNT(DISTINCT sku) FROM scans WHERE sku != ''"
        ).fetchone()[0]
    return jsonify(
        {
            "total": total,
            "unique_skus": unique,
            "rows": [dict(row) for row in rows],
        }
    )


@app.route("/export.csv")
def export_csv():
    with db() as conn:
        rows = conn.execute(
            "SELECT sku, name, qty, raw, scanned_at FROM scans ORDER BY id"
        ).fetchall()
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["sku", "name", "qty", "raw_qr_data", "scanned_at"])
    for row in rows:
        writer.writerow([row["sku"], row["name"], row["qty"], row["raw"], row["scanned_at"]])
    return Response(
        out.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=stockscan.csv"},
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
