#!/usr/bin/env python3
"""Probe the official Statbel municipal road-safety workbooks."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.request import Request, urlopen

from openpyxl import load_workbook

SOURCES = {
    "accidents_per_100km": "https://statbel.fgov.be/sites/default/files/files/documents/mobiliteit/1.1%20Verkeer/1.1.1%20Verkeersongevallen%20en%20-slachtoffers/Accidents_Reg_Prov_100%20km_STATBEL-NL.xlsx",
    "serious_casualties_per_100km": "https://statbel.fgov.be/sites/default/files/files/documents/mobiliteit/1.1%20Verkeer/1.1.1%20Verkeersongevallen%20en%20-slachtoffers/Victim_Acc_Reg_Prov_100%20km_STATBEL-NL.xlsx",
}


def main() -> None:
    report = {"sources": {}}
    raw_dir = Path("statbel-road-safety-raw")
    raw_dir.mkdir(exist_ok=True)
    for key, url in SOURCES.items():
        request = Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
        with urlopen(request, timeout=120) as response:
            payload = response.read()
        path = raw_dir / f"{key}.xlsx"
        path.write_bytes(payload)
        workbook = load_workbook(path, read_only=True, data_only=True)
        sheets = []
        for worksheet in workbook.worksheets:
            rows = []
            for row in worksheet.iter_rows(min_row=1, max_row=min(35, worksheet.max_row), values_only=True):
                rows.append([value.isoformat() if hasattr(value, "isoformat") else value for value in row[:18]])
            sheets.append({
                "name": worksheet.title,
                "maxRow": worksheet.max_row,
                "maxColumn": worksheet.max_column,
                "preview": rows,
            })
        report["sources"][key] = {
            "url": url,
            "bytes": len(payload),
            "sheets": sheets,
        }
        workbook.close()
    Path("statbel-road-safety-probe.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
