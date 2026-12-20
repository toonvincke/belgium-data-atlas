#!/usr/bin/env python3
"""Inspect Statbel's official annual LFS high-value dataset API schema."""
from __future__ import annotations

import json
import urllib.request
from collections import Counter

BASE = "https://opendata-api.statbel.fgov.be"
TABLES = ["tf_hvd_lfs_employment", "tf_hvd_lfs_unemployment"]


def get_json(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = response.read()
        return json.loads(payload), response.headers


def main():
    root, _ = get_json(BASE + "/")
    paths = sorted(root.get("paths", {}).keys())
    report = {"apiPaths": paths, "tables": {}}
    for table in TABLES:
        rows, headers = get_json(f"{BASE}/{table}?limit=1000")
        if not isinstance(rows, list):
            raise SystemExit(f"{table}: expected JSON array, got {type(rows).__name__}: {rows!r}")
        keys = sorted({key for row in rows for key in row})
        table_report = {
            "rowCountFetched": len(rows),
            "contentRange": headers.get("Content-Range"),
            "columns": keys,
            "sample": rows[:8],
            "distinct": {},
        }
        for key in keys:
            values = [row.get(key) for row in rows]
            unique = list(dict.fromkeys(values))
            if len(unique) <= 80:
                table_report["distinct"][key] = unique
            elif key in ("ID_CUBE", "CD_PROPERTY", "CD_YEAR", "CD_QUARTER", "CD_NUTS_LVL2"):
                table_report["distinct"][key] = {
                    "count": len(unique),
                    "first": unique[:30],
                }
        report["tables"][table] = table_report
        print(f"\n=== {table} ===")
        print(json.dumps(table_report, ensure_ascii=False, indent=2))
    with open("statbel-labour-api-probe.json", "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
