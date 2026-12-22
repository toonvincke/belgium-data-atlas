#!/usr/bin/env python3
"""Read-only inspection of Statbel's Census 2021 municipal commuting matrix."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import requests
from openpyxl import load_workbook

SOURCE_URL = (
    "https://statbel.fgov.be/sites/default/files/files/documents/"
    "Census2021/T01_BE_LPW_REFNIS_07JAN25_NL.xlsx"
)
OUT = Path("statbel-commuting-matrix-probe")
OUT.mkdir(exist_ok=True)
WORKBOOK_PATH = OUT / "census-2021-commuting-municipality-matrix.xlsx"
session = requests.Session()
session.headers.update({
    "User-Agent": "BelgiumInsight-Statbel-Census-Commuting-Probe/1.0",
    "Accept": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
})

response = session.get(SOURCE_URL, timeout=120)
response.raise_for_status()
WORKBOOK_PATH.write_bytes(response.content)
if not response.content.startswith(b"PK"):
    raise RuntimeError(
        "Statbel URL did not return an XLSX/ZIP payload: "
        + response.text[:500]
    )

workbook = load_workbook(WORKBOOK_PATH, read_only=True, data_only=True)
report: dict[str, Any] = {
    "publisher": "Statbel",
    "dataset": "Census - Werkende bevolking naar verblijfplaats en gemeente van tewerkstelling",
    "source_url": SOURCE_URL,
    "download": {
        "status": response.status_code,
        "content_type": response.headers.get("content-type"),
        "bytes": len(response.content),
    },
    "sheet_names": workbook.sheetnames,
    "sheets": [],
    "warnings": [
        "Census 2021 is a single snapshot, not an annual time series.",
        "The 2021 municipality geography must be reconciled to the current 565 municipalities before product use.",
        "Unknown, confidential, suppressed or unallocated records must remain distinct; do not impute them.",
    ],
}

code_pattern = re.compile(r"(?<!\d)(\d{5})(?!\d)")
for worksheet in workbook.worksheets:
    max_rows = worksheet.max_row or 0
    max_columns = worksheet.max_column or 0
    sample = []
    first_column_values = []
    first_row_values = []
    code_cells = []
    numeric_count = 0
    numeric_sum = 0.0
    nonempty_count = 0
    blank_count = 0
    row_sum_samples = []

    for row_index, row in enumerate(worksheet.iter_rows(values_only=True), start=1):
        values = list(row)
        if row_index <= 12:
            sample.append(values[:12])
        if row_index == 1:
            first_row_values = values[:max_columns]
        if values:
            first_column_values.append(values[0])
        row_numeric = []
        for column_index, value in enumerate(values, start=1):
            if value is None or value == "":
                blank_count += 1
                continue
            nonempty_count += 1
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                numeric_count += 1
                numeric_sum += float(value)
                row_numeric.append(float(value))
            for match in code_pattern.finditer(str(value)):
                code_cells.append({
                    "row": row_index,
                    "column": column_index,
                    "code": match.group(1),
                    "label": str(value)[:160],
                })
        if row_index <= 12:
            row_sum_samples.append(sum(row_numeric))

    first_col_codes = []
    for value in first_column_values:
        if value is None:
            continue
        match = code_pattern.search(str(value))
        if match:
            first_col_codes.append(match.group(1))

    top_left = sample[0] if sample else []
    report["sheets"].append({
        "name": worksheet.title,
        "max_rows": max_rows,
        "max_columns": max_columns,
        "nonempty_cells": nonempty_count,
        "blank_cells": blank_count,
        "numeric_cells": numeric_count,
        "numeric_cell_sum": numeric_sum,
        "first_row": first_row_values[:40],
        "sample_top_left_12x12": sample,
        "first_column_unique_values": len(set(map(str, first_column_values))),
        "first_column_5_digit_codes": sorted(set(first_col_codes)),
        "first_column_code_count": len(set(first_col_codes)),
        "all_5_digit_code_count": len(set(item["code"] for item in code_cells)),
        "sample_code_cells": code_cells[:80],
        "sample_first_rows_numeric_sums": row_sum_samples,
        "interpretation_hint": (
            "Potential municipality-to-municipality matrix; verify header and "
            "row/column geography labels before calculating flows."
        ),
    })

workbook.close()
(OUT / "report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(json.dumps({
    "download": report["download"],
    "sheet_names": report["sheet_names"],
    "sheets": [
        {
            "name": sheet["name"],
            "rows": sheet["max_rows"],
            "columns": sheet["max_columns"],
            "numeric_cells": sheet["numeric_cells"],
            "unique_first_column_codes": sheet["first_column_code_count"],
            "unique_all_codes": sheet["all_5_digit_code_count"],
            "sample": sheet["sample_top_left_12x12"][:5],
        }
        for sheet in report["sheets"]
    ],
    "artifact": str(OUT),
}, ensure_ascii=False, indent=2))
