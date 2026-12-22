#!/usr/bin/env python3
"""Probe the Statbel municipal household car-ownership workbook without publishing data."""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

import openpyxl
import urllib.request

SOURCE_URL = (
    "https://statbel.fgov.be/sites/default/files/files/opendata/"
    "Aantal%20wagens%20volgens%20huishoudtype%20per%20gemeente/"
    "TF_CAR_HHTYPE_MUNTY.xlsx"
)
SOURCE_PAGE_URL = "https://statbel.fgov.be/nl/open-data/aantal-wagens-volgens-huishoudtype-gemeente"
OUT_DIR = Path("artifacts")
WORKBOOK_PATH = OUT_DIR / "TF_CAR_HHTYPE_MUNTY.xlsx"
REPORT_PATH = OUT_DIR / "statbel-household-car-ownership-probe.json"

def clean(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)

def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        SOURCE_URL,
        headers={
            "User-Agent": "Belgium-Data-Atlas-Statbel-Household-Car-Probe/1.0",
            "Accept": "*/*",
            "Referer": SOURCE_PAGE_URL,
        },
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        payload = response.read()
        download_metadata = {
            "httpStatus": getattr(response, "status", 200),
            "contentType": response.headers.get("Content-Type"),
            "contentLength": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    if len(payload) < 1000:
        raise RuntimeError(f"Unexpectedly small Statbel workbook download: {len(payload)} bytes")
    WORKBOOK_PATH.write_bytes(payload)
    digest = download_metadata["sha256"]

    workbook = openpyxl.load_workbook(WORKBOOK_PATH, data_only=True, read_only=True)
    sheets = []
    for sheet in workbook.worksheets:
        preview = []
        for row_index, row in enumerate(sheet.iter_rows(values_only=True), start=1):
            values = [clean(value) for value in row]
            if any(value is not None for value in values):
                preview.append({"row": row_index, "values": values})
            if len(preview) >= 30:
                break

        nonempty_rows = 0
        for row in sheet.iter_rows(values_only=True):
            if any(value is not None for value in row):
                nonempty_rows += 1

        sheets.append({
            "name": sheet.title,
            "maxRow": sheet.max_row,
            "maxColumn": sheet.max_column,
            "nonemptyRows": nonempty_rows,
            "preview": preview,
        })

    report = {
        "sourcePageUrl": SOURCE_PAGE_URL,
        "sourceUrl": SOURCE_URL,
        "retrievedAt": datetime.now().astimezone().isoformat(),
        "download": download_metadata,
        "workbook": {
            "sheetNames": workbook.sheetnames,
            "sheets": sheets,
        },
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "source": SOURCE_URL,
        "bytes": len(payload),
        "sha256": digest,
        "sheets": [{"name": s["name"], "rows": s["maxRow"], "columns": s["maxColumn"]} for s in sheets],
        "report": str(REPORT_PATH),
    }, ensure_ascii=False))

if __name__ == "__main__":
    main()
