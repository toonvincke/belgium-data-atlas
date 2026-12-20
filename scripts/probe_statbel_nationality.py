#!/usr/bin/env python3
"""Download and inspect Statbel's public municipal nationality workbook.

This is a source-schema probe only: it never commits the source workbook or
turns the data into product indicators. It writes a compact JSON preview that
can be reviewed before an importer is approved.
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from tempfile import NamedTemporaryFile

from openpyxl import load_workbook

SOURCE_URL = (
    "https://statbel.fgov.be/sites/default/files/files/documents/bevolking/"
    "5.1%20Structuur%20van%20de%20bevolking/popstranger-1992-nl.xlsx"
)
OUTPUT = Path("artifacts/statbel-nationality-workbook-probe.json")


def clean(value):
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def main() -> None:
    request = urllib.request.Request(
        SOURCE_URL,
        headers={"User-Agent": "BelgiumInsightDataAudit/1.0"},
    )
    with NamedTemporaryFile(suffix=".xlsx") as source_file:
        with urllib.request.urlopen(request, timeout=90) as response:
            payload = response.read()
        source_file.write(payload)
        source_file.flush()

        workbook = load_workbook(source_file.name, read_only=True, data_only=True)
        sheets = []
        for worksheet in workbook.worksheets:
            first_rows = [
                [clean(value) for value in row]
                for row in worksheet.iter_rows(min_row=1, max_row=min(20, worksheet.max_row or 20), values_only=True)
            ]
            last_start = max(1, (worksheet.max_row or 1) - 9)
            last_rows = [
                [clean(value) for value in row]
                for row in worksheet.iter_rows(min_row=last_start, max_row=worksheet.max_row or last_start, values_only=True)
            ]
            sheets.append({
                "name": worksheet.title,
                "max_row": worksheet.max_row,
                "max_column": worksheet.max_column,
                "first_rows": first_rows,
                "last_rows": last_rows,
            })
        workbook.close()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps({
        "source_url": SOURCE_URL,
        "download_bytes": len(payload),
        "sheet_count": len(sheets),
        "sheets": sheets,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Downloaded {len(payload):,} bytes from Statbel")
    print(f"Workbook contains {len(sheets)} sheets")
    for sheet in sheets:
        print(f"- {sheet['name']}: {sheet['max_row']} rows × {sheet['max_column']} columns")
        for row in sheet["first_rows"][:8]:
            print("  ", row)


if __name__ == "__main__":
    main()
