#!/usr/bin/env python3
"""Inspect Statbel's official annual LFS high-value dataset API schema."""
from __future__ import annotations

import json
import urllib.parse
import urllib.request

BASE = "https://opendata-api.statbel.fgov.be"
TABLES = {
    "tf_hvd_lfs_employment": "MS_EMPMT_RATE",
    "tf_hvd_lfs_unemployment": "MS_UNEMPMT_RATE",
}
SELECT = "ID_CUBE,CD_YEAR,CD_QUARTER,CD_SEX,CD_EMPMT_AGE,CD_NUTS_LVL2,CD_ISCED_2011,CD_PROPERTY,MS_VALUE,TX_NUTS_LVL2_DESCR_NL"


def get_json(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.loads(response.read()), response.headers


def main():
    root, _ = get_json(BASE + "/")
    report = {"apiPaths": sorted(root.get("paths", {}).keys()), "tables": {}}
    for table, property_code in TABLES.items():
        params = {
            "select": SELECT,
            "CD_QUARTER": "eq.TOTAL",
            "CD_SEX": "eq.TOTAL",
            "CD_EMPMT_AGE": "eq.TOTAL",
            "CD_ISCED_2011": "eq.TOTAL",
            "CD_PROPERTY": f"eq.{property_code}",
            "order": "CD_YEAR.desc,CD_NUTS_LVL2.asc",
            "limit": "1000",
        }
        url = f"{BASE}/{table}?{urllib.parse.urlencode(params)}"
        rows, headers = get_json(url)
        if not isinstance(rows, list):
            raise SystemExit(f"{table}: expected JSON array, got {type(rows).__name__}: {rows!r}")
        table_report = {
            "rowCountFetched": len(rows),
            "contentRange": headers.get("Content-Range"),
            "columns": sorted({key for row in rows for key in row}),
            "rows": rows,
        }
        report["tables"][table] = table_report
        print(f"\n=== {table} ===")
        print(f"Fetched {len(rows)} rows; Content-Range={headers.get('Content-Range')}")
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    with open("statbel-labour-api-probe.json", "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
