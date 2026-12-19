#!/usr/bin/env python3
"""Inspect the official Statbel municipal household workbook before import.

This diagnostic deliberately does not publish values. It reports the workbook
layout so the production importer can be implemented against verified headers.
"""
from __future__ import annotations

import io
import urllib.request
from openpyxl import load_workbook

SOURCE_PAGE = "https://statbel.fgov.be/nl/structuur-van-de-bevolking"
SOURCE_FILE = (
    "https://statbel.fgov.be/sites/default/files/files/documents/bevolking/"
    "5.1%20Structuur%20van%20de%20bevolking/pop-typeHH_NLv2.xlsx"
)

request = urllib.request.Request(
    SOURCE_FILE,
    headers={"User-Agent": "BelgiumDataAtlas/1.0 (Statbel open-data ingestion)"},
)
with urllib.request.urlopen(request, timeout=120) as response:
    payload = response.read()
    print(f"Statbel household workbook: HTTP {response.status}; {len(payload):,} bytes")
    print(f"Resolved source URL: {response.geturl()}")
if len(payload) < 100_000:
    raise SystemExit(f"Unexpectedly small Statbel workbook: {len(payload)} bytes")

workbook = load_workbook(io.BytesIO(payload), read_only=True, data_only=True)
print("WORKSHEETS:", workbook.sheetnames)
for sheet in workbook.worksheets:
    print(f"\nSHEET {sheet.title!r} rows={sheet.max_row} cols={sheet.max_column}")
    for row in sheet.iter_rows(min_row=1, max_row=min(sheet.max_row or 1, 24), values_only=True):
        values = list(row[:24])
        while values and values[-1] is None:
            values.pop()
        print(repr(values))
workbook.close()
