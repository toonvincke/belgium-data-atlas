#!/usr/bin/env python3
"""Download and inspect the RVA's official municipal full-unemployment workbook."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import xlrd

URL = "https://www.rva.be/sites/default/files/assets/statistiques/113/CCI_Commune_Statut_UP_NL.xls"
OUT = Path("rva-unemployment")
OUT.mkdir(exist_ok=True)
target = OUT / "CCI_Commune_Statut_UP_NL.xls"

request = urllib.request.Request(URL, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
with urllib.request.urlopen(request, timeout=90) as response:
    payload = response.read()
    print(f"RVA download: HTTP {response.status}; {len(payload):,} bytes; {response.headers.get('Content-Type')}")

if len(payload) < 10_000:
    raise SystemExit(f"Downloaded RVA workbook is unexpectedly small: {len(payload)} bytes")
target.write_bytes(payload)

book = xlrd.open_workbook(target, on_demand=True)
preview = {"sourceUrl": URL, "bytes": len(payload), "sheets": []}
for sheet in book.sheets():
    rows = []
    for row_index in range(min(sheet.nrows, 28)):
        values = [sheet.cell_value(row_index, col) for col in range(min(sheet.ncols, 16))]
        rows.append(values)
    preview["sheets"].append({
        "name": sheet.name,
        "rows": sheet.nrows,
        "columns": sheet.ncols,
        "preview": rows,
    })
    print(f"\nSHEET {sheet.name}: {sheet.nrows} rows x {sheet.ncols} columns")
    for row in rows[:20]:
        print(row)

(OUT / "preview.json").write_text(json.dumps(preview, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
book.release_resources()
print("Inspection complete.")
