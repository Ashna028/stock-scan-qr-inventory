# StockScan — QR Inventory Scanner

StockScan reads QR stock labels straight from a shelf photo. Upload one photo with many labels in it. The app finds every code, marks each one with a numbered box, then saves the items to a stock log you can export as CSV.

Small shops usually count stock by hand or with a scanner gun that reads one label at a time. StockScan works with the phone photo you already have. One picture of a shelf can log the whole shelf.

## Features

- **Multi-code scanning** — reads every QR label in a single photo using OpenCV
- **Numbered result photo** — each code gets a box plus a number so you can match the list to the shelf
- **Smart stock labels** — labels carry SKU, item name plus quantity in one code
- **Label maker** — type a SKU, name plus quantity to download a printable PNG label
- **Stock log** — every scan is saved to SQLite with its time
- **Live dashboard** — total labels scanned plus unique SKU count
- **CSV export** — download the full stock log for Excel or Sheets
- **One-click demo** — a built-in demo shelf with three labels to try instantly
- **Any QR code works** — plain text codes plus link codes are shown too
- **Polished dashboard** — light warehouse theme with a shelf scan preview, icon stat cards, a stock mix ring plus a dark mode toggle

## How it works

1. The uploaded photo is decoded with OpenCV.
2. `QRCodeDetector` finds each code in the frame.
3. Stock payloads like `ITEM:SKU-101|Notebook A5|Qty:24` are split into SKU, name plus quantity.
4. Results are drawn back onto the photo, stored in SQLite, then shown on the dashboard.

## Tech stack

- Python
- Flask
- OpenCV
- NumPy
- SQLite
- HTML, CSS plus JavaScript

## Run it locally

```bash
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. Click **Try the demo shelf** to see it work without a photo of your own.

## Project structure

```
stock-scan-qr-inventory/
├── app.py              # Flask routes plus SQLite stock log
├── qr_engine.py        # QR detection, label maker, demo shelf
├── static/
│   └── favicon.svg     # QR label favicon
├── templates/
│   └── index.html      # Single-page interface
├── tests/
│   └── test_qr.py      # Engine tests
└── requirements.txt
```

## Tests

```bash
python -m pytest tests/
```

The tests cover the three-label demo shelf, a label scan round trip, payload parsing plus bad file handling.

## Built by

Ashna Irfan — BS Artificial Intelligence student at Green International University, Lahore. This is project five in my Computer Vision series.
