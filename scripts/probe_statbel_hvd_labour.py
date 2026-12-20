#!/usr/bin/env python3
"""Inspect official Statbel labour-market APIs."""
from __future__ import annotations

import json
import urllib.parse
import urllib.request

BASE = "https://opendata-api.statbel.fgov.be"
TABLES = ["tf_hvd_lfs_employment", "tf_hvd_lfs_unemployment"]
BE_STAT_VIEWS = {
    "employment_20_64": "https://bestat.statbel.fgov.be/bestat/api/views/1a757232-67e0-46e0-b6d0-6c9a7e0b8ef1/result/JSON",
    "employment_unemployment_activity": "https://bestat.statbel.fgov.be/bestat/api/views/16151038-f5d2-4435-96bd-85add60a006d/result/JSON",
}


def get_json(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0", "Prefer": "count=exact"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.loads(response.read()), response.headers


def main():
    report = {"hvd": {}, "beStat": {}}
    for table in TABLES:
        results = []
        filters = [
            {},
            {"CD_YEAR": "eq.2024"},
            {"CD_YEAR": "eq.2025"},
            {"CD_YEAR": "eq.2026"},
            {"CD_EMPMT_AGE": "eq.TOTAL"},
            {"CD_SEX": "eq.TOTAL"},
            {"CD_SEX": "eq.TOTAL", "CD_EMPMT_AGE": "eq.TOTAL"},
            {"CD_SEX": "eq.TOTAL", "CD_EMPMT_AGE": "eq.TOTAL", "CD_NUTS_LVL2": "eq.BE10"},
        ]
        for filter_set in filters:
            params = {**filter_set, "limit": "10"}
            rows, headers = get_json(f"{BASE}/{table}?{urllib.parse.urlencode(params)}")
            results.append({
                "filters": filter_set,
                "countFetched": len(rows) if isinstance(rows, list) else None,
                "contentRange": headers.get("Content-Range"),
                "sample": rows[:3] if isinstance(rows, list) else rows,
            })
        report["hvd"][table] = results

    for name, url in BE_STAT_VIEWS.items():
        data, _ = get_json(url)
        facts = data.get("facts", []) if isinstance(data, dict) else []
        report["beStat"][name] = {
            "rowCount": len(facts),
            "columns": sorted({key for row in facts for key in row}),
            "regions": sorted({row.get("Région") for row in facts if row.get("Région")}),
            "years": sorted({row.get("Année") for row in facts if row.get("Année")}),
            "sample": facts[:8],
        }
    with open("statbel-labour-api-probe.json", "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
