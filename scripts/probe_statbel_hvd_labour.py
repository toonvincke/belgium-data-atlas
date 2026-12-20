#!/usr/bin/env python3
"""Inspect Statbel's official annual LFS high-value dataset API schema."""
from __future__ import annotations

import json
import urllib.parse
import urllib.request

BASE = "https://opendata-api.statbel.fgov.be"
TABLES = ["tf_hvd_lfs_employment", "tf_hvd_lfs_unemployment"]
FILTERS = [
    {},
    {"CD_YEAR": "eq.2025"},
    {"CD_EMPMT_AGE": "eq.TOTAL"},
    {"CD_SEX": "eq.TOTAL"},
    {"CD_PROPERTY": "eq.MS_EMPMT_RATE"},
    {"CD_NUTS_LVL2": "eq.BE10"},
    {"CD_SEX": "eq.TOTAL", "CD_EMPMT_AGE": "eq.TOTAL"},
    {"CD_SEX": "eq.TOTAL", "CD_EMPMT_AGE": "eq.TOTAL", "CD_QUARTER": "eq.TOTAL"},
]


def get_json(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0", "Prefer": "count=exact"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.loads(response.read()), response.headers


def main():
    report = {}
    for table in TABLES:
        results = []
        for filters in FILTERS:
            params = {**filters, "limit": "10"}
            url = f"{BASE}/{table}?{urllib.parse.urlencode(params)}"
            rows, headers = get_json(url)
            results.append({
                "filters": filters,
                "countFetched": len(rows) if isinstance(rows, list) else None,
                "contentRange": headers.get("Content-Range"),
                "sample": rows[:3] if isinstance(rows, list) else rows,
            })
        report[table] = results
        print(f"\n=== {table} ===")
        print(json.dumps(results, ensure_ascii=False, indent=2))
    with open("statbel-labour-api-probe.json", "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
