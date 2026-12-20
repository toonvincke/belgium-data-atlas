#!/usr/bin/env python3
"""Inspect and aggregate Statbel's annual VAT-enterprise survival open-data file."""
from __future__ import annotations

import csv
import io
import json
import urllib.request
import zipfile
from pathlib import Path
from collections import Counter, defaultdict

URLS = {
    "2008": "https://statbel.fgov.be/sites/default/files/files/opendata/TF_VAT_SURVIVAL/TF_VAT_SURVIVALS_2008.zip",
    "2025": "https://statbel.fgov.be/sites/default/files/files/opendata/TF_VAT_SURVIVAL/TF_VAT_SURVIVALS_2025.zip",
}
DCAT_URL = "https://doc.statbel.be/publications/DCAT/DCAT_opendata_datasets.ttl"
DIMENSIONS = [
    "CD_YEAR", "CD_LGL_CO_TYP", "TX_LGL_CO_TYP_NL", "CD_RGN_REFNIS",
    "TX_RGN_DESCR_NL", "CD_PROV_REFNIS", "TX_PROV_DESCR_NL",
    "CD_CLS_WRKR", "TX_CLS_WRKR_NL", "CD_NACE_LVL1", "CD_NACE_LVL2",
]


def main():
    downloaded = {}
    for label, url in URLS.items():
        request = urllib.request.Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
        with urllib.request.urlopen(request, timeout=120) as response:
            downloaded[label] = (url, response.read())
    for label, (_, payload) in downloaded.items():
        Path(f"statbel-survival-source-{label}.zip").write_bytes(payload)
    dcat_request = urllib.request.Request(DCAT_URL, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
    with urllib.request.urlopen(dcat_request, timeout=120) as response:
        dcat = response.read().decode("utf-8", errors="replace")
    Path("statbel-dcat-opendata.ttl").write_text(dcat, encoding="utf-8")
    dcat_lines = dcat.splitlines()
    dcat_context = []
    for index, line in enumerate(dcat_lines):
        if "Survivals of VAT-registered enterprises" in line:
            dcat_context.extend(dcat_lines[max(0, index - 8):min(len(dcat_lines), index + 25)])
    report = {"dcatUrl": DCAT_URL, "dcatContext": dcat_context, "versions": {}}
    for label, (url, payload) in downloaded.items():
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            name = next(item for item in archive.namelist() if item.lower().endswith(".txt"))
            text = archive.read(name).decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text), delimiter="|")
        rows = list(reader)
        version_report = {
            "url": url,
            "downloadBytes": len(payload),
            "dataFile": name,
            "rowCount": len(rows),
            "columns": reader.fieldnames,
            "distinct": {},
            "yearCoverage": sorted({row["CD_YEAR"] for row in rows}),
            "publishedValueCrossChecks": {},
        }
        for column in DIMENSIONS:
            values = Counter(row.get(column, "") for row in rows)
            version_report["distinct"][column] = {
                "count": len(values),
                "values": [{"value": key, "rows": count} for key, count in values.most_common(100)],
            }
        for year in ("2024", "2020"):
            year_rows = [row for row in rows if row["CD_YEAR"] == year]
            version_report["publishedValueCrossChecks"][year] = {
                "rows": len(year_rows),
                "sample": year_rows[:5],
            }
        report["versions"][label] = version_report

    with open("statbel-enterprise-survival-probe.json", "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
