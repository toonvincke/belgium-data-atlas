#!/usr/bin/env python3
"""Download and inspect official Statbel housing workbooks for the housing-domain source audit.

This is a non-production probe. It does not modify generated application data.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from openpyxl import load_workbook

BASE = "https://statbel.fgov.be/sites/default/files/files/documents"
SOURCES = {
    "census_occupied_dwellings": f"{BASE}/Census2021/T04_OCS_BE_NL.XLSX",
    "census_building_type": f"{BASE}/Census2021/T04_TOB_BE_NL.XLSX",
    "census_ownership": f"{BASE}/Census2021/T04_OWS_BE_NL.XLSX",
    "census_construction_period": f"{BASE}/Census2021/T04_POC_BE_NL.XLSX",
    "census_bathing_facilities": f"{BASE}/Census2021/T04_BAT_BE_NL.XLSX",
    "census_room_density": f"{BASE}/Census2021/T04_DRM_BE_NL.XLSX",
    "census_occupants": f"{BASE}/Census2021/T04_NOC_BE_NL.XLSX",
    "census_number_of_rooms": f"{BASE}/Census2021/T04_NOR_BE_NL.XLSX",
    "census_heating_type": f"{BASE}/Census2021/T04_TOH_BE_NL.XLSX",
    "building_permits_monthly_2012_latest": "https://statbel.fgov.be/sites/default/files/files/documents/Bouwen%20%26%20wonen/2.4%20Bouwvergunningen/BV_tabmaand_EN.xlsx",
    "building_permits_annual_1996_latest": "https://statbel.fgov.be/sites/default/files/files/documents/Bouwen%20%26%20wonen/2.4%20Bouwvergunningen/BV_tabjaar_EN.xlsx",
    "building_permits_monthly_1996_2011": "https://statbel.fgov.be/sites/default/files/files/documents/Bouwen%20%26%20wonen/2.4%20Bouwvergunningen/BV_tabmaand_1996-2011_EN.xlsx",
}

def clean(value):
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)

def inspect_workbook(path: Path):
    wb = load_workbook(path, read_only=True, data_only=True)
    sheets = []
    for ws in wb.worksheets:
        preview = []
        for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row or 1, 18), max_col=min(ws.max_column or 1, 16), values_only=True):
            values = [clean(v) for v in row]
            while values and values[-1] is None:
                values.pop()
            if any(v is not None for v in values):
                preview.append(values)
        sheets.append({
            "name": ws.title,
            "max_row": ws.max_row,
            "max_column": ws.max_column,
            "preview": preview,
        })
    wb.close()
    return {"sheet_count": len(sheets), "sheets": sheets}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="housing-source-probe.json")
    parser.add_argument("--download-dir", default="/tmp/statbel-housing-probe")
    args = parser.parse_args()
    download_dir = Path(args.download_dir)
    download_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "probe": "Statbel housing and real estate source audit",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sources": {},
    }
    successes = 0
    for key, url in SOURCES.items():
        record = {"url": url}
        target = download_dir / f"{key}.xlsx"
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "BelgiumInsight-Statbel-Source-Audit/1.0"})
            with urllib.request.urlopen(request, timeout=90) as response, target.open("wb") as output:
                output.write(response.read())
                record["http_status"] = response.status
                record["bytes"] = target.stat().st_size
            if target.stat().st_size < 1000:
                raise ValueError(f"download unexpectedly small ({target.stat().st_size} bytes)")
            record.update(inspect_workbook(target))
            record["status"] = "inspected"
            successes += 1
            print(f"OK {key}: {record['bytes']} bytes, {record['sheet_count']} sheets")
        except Exception as exc:
            record["status"] = "error"
            record["error"] = f"{type(exc).__name__}: {exc}"
            print(f"ERROR {key}: {record['error']}", file=sys.stderr)
        report["sources"][key] = record
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Inspected {successes}/{len(SOURCES)} workbooks; report: {args.output}")
    return 0 if successes else 1

if __name__ == "__main__":
    raise SystemExit(main())
