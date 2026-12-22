#!/usr/bin/env python3
"""Probe Statbel municipal and provincial household car-ownership workbooks."""
from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import date, datetime
from pathlib import Path
from typing import Any

import openpyxl

OUT_DIR = Path("artifacts")
REPORT_PATH = OUT_DIR / "statbel-household-car-ownership-probe.json"
WORKBOOKS = {
    "municipal": {
        "sourcePageUrl": "https://statbel.fgov.be/nl/open-data/aantal-wagens-volgens-huishoudtype-gemeente",
        "url": (
            "https://statbel.fgov.be/sites/default/files/files/opendata/"
            "Aantal%20wagens%20volgens%20huishoudtype%20per%20gemeente/"
            "TF_CAR_HHTYPE_MUNTY.xlsx"
        ),
        "path": OUT_DIR / "TF_CAR_HHTYPE_MUNTY.xlsx",
    },
    "provincial": {
        "sourcePageUrl": "https://statbel.fgov.be/nl/open-data/aantal-wagens-volgens-huishoudtype-per-provincie",
        "url": (
            "https://statbel.fgov.be/sites/default/files/files/opendata/"
            "Aantal%20wagens%20per%20provincie/TF_CAR_HHTYPE_PROV.xlsx"
        ),
        "path": OUT_DIR / "TF_CAR_HHTYPE_PROV.xlsx",
    },
}

def clean(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)

def download_workbook(name: str, spec: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(
        spec["url"],
        headers={
            "User-Agent": "Belgium-Data-Atlas-Statbel-Household-Car-Probe/1.0",
            "Accept": "*/*",
            "Referer": spec["sourcePageUrl"],
        },
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        payload = response.read()
        metadata = {
            "httpStatus": getattr(response, "status", 200),
            "contentType": response.headers.get("Content-Type"),
            "contentLength": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    if len(payload) < 1000:
        raise RuntimeError(f"{name}: unexpectedly small download ({len(payload)} bytes)")
    spec["path"].write_bytes(payload)

    workbook = openpyxl.load_workbook(spec["path"], data_only=True, read_only=True)
    sheets = []
    for sheet in workbook.worksheets:
        preview = []
        nonempty_rows = 0
        for row_index, row in enumerate(sheet.iter_rows(values_only=True), start=1):
            values = [clean(value) for value in row]
            if any(value is not None for value in values):
                nonempty_rows += 1
                if len(preview) < 30:
                    preview.append({"row": row_index, "values": values})
        sheets.append({
            "name": sheet.title,
            "maxRow": sheet.max_row,
            "maxColumn": sheet.max_column,
            "nonemptyRows": nonempty_rows,
            "preview": preview,
        })
    workbook.close()
    return {
        "sourcePageUrl": spec["sourcePageUrl"],
        "sourceUrl": spec["url"],
        "fileName": spec["path"].name,
        "download": metadata,
        "sheetNames": workbook.sheetnames,
        "sheets": sheets,
    }

def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = {name: download_workbook(name, spec) for name, spec in WORKBOOKS.items()}
    report = {
        "retrievedAt": datetime.now().astimezone().isoformat(),
        "workbooks": results,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "workbooks": {
            name: {
                "bytes": result["download"]["contentLength"],
                "sha256": result["download"]["sha256"],
                "sheets": [
                    {"name": sheet["name"], "rows": sheet["maxRow"], "columns": sheet["maxColumn"]}
                    for sheet in result["sheets"]
                ],
            }
            for name, result in results.items()
        },
        "report": str(REPORT_PATH),
    }, ensure_ascii=False))

if __name__ == "__main__":
    main()
