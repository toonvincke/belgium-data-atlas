#!/usr/bin/env python3
"""Inspect Statbel Census 2021 municipal labour-market workbooks."""
from __future__ import annotations

import urllib.request
from pathlib import Path
from openpyxl import load_workbook

FILES = {
    "age_status": "https://statbel.fgov.be/sites/default/files/files/documents/Census2021/T01_CAS_AGE_BE_NL.XLSX",
    "employed_by_age": "https://statbel.fgov.be/sites/default/files/files/documents/Census2021/T01_EMP_AGE_BE_NL.XLSX",
}
OUT = Path("/tmp/census-employment")
OUT.mkdir(parents=True, exist_ok=True)

for name, url in FILES.items():
    path = OUT / f"{name}.xlsx"
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
        print(f"\n{name}: HTTP {response.status}; {len(payload):,} bytes; {response.headers.get('Content-Type')}")
    path.write_bytes(payload)
    wb = load_workbook(path, read_only=True, data_only=True)
    print("Sheets:", wb.sheetnames)
    for ws in wb.worksheets:
        print(f"Sheet {ws.title}: {ws.max_row} rows x {ws.max_column} columns")
        for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row, 15), values_only=True):
            print(row[:min(ws.max_column, 12)])
    wb.close()
