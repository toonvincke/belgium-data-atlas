#!/usr/bin/env python3
"""Extract the regional annual LFS series from Statbel beSTAT for validation."""
from __future__ import annotations

import json
import urllib.request

VIEWS = {
    "employment20to64": {
        "url": "https://bestat.statbel.fgov.be/bestat/api/views/1a757232-67e0-46e0-b6d0-6c9a7e0b8ef1/result/JSON",
        "year": "Année",
        "gender": "Sexe",
        "total_gender": None,
        "geography": "Région",
        "value": "Taux d'emploi",
        "age_key": "Classe d'âge (15-19 / 20-64)",
        "age_value": "De 20 à 64 ans",
    },
    "unemployment15to64_and_activity15to64": {
        "url": "https://bestat.statbel.fgov.be/bestat/api/views/16151038-f5d2-4435-96bd-85add60a006d/result/JSON",
        "year": "Year",
        "gender": "Gender",
        "total_gender": None,
        "geography": "Region",
        "value": None,
    },
}
YEARS = {str(year) for year in range(2021, 2026)}


def fetch(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.loads(response.read())


def main():
    report = {}
    for name, spec in VIEWS.items():
        facts = fetch(spec["url"])["facts"]
        selected = []
        for row in facts:
            if row.get(spec["year"]) not in YEARS:
                continue
            if row.get(spec["gender"]) is not spec["total_gender"]:
                continue
            if row.get("Total") != "Total":
                continue
            if spec.get("age_key") and row.get(spec["age_key"]) != spec["age_value"]:
                continue
            selected.append(row)
        report[name] = {
            "rowCount": len(selected),
            "columns": sorted({key for row in selected for key in row}),
            "geographies": sorted({row.get(spec["geography"]) or "BELGIUM" for row in selected}),
            "rows": selected,
        }
    with open("statbel-labour-api-probe.json", "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
