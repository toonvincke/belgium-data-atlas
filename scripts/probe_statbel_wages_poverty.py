#!/usr/bin/env python3
"""Probe official Statbel wage and EU-SILC open-data sources."""
from __future__ import annotations

import csv
import io
import json
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

WAGE_URL = "https://bestat.statbel.fgov.be/bestat/api/views/a7a748a8-15aa-439e-8664-f024950728d7/result/JSON"
POVERTY_URL = "https://statbel.fgov.be/sites/default/files/files/opendata/TF_SOC_SILC_SDG/TF_SOC_SILC_SDG.zip"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def main():
    wage_bytes = fetch(WAGE_URL)
    poverty_bytes = fetch(POVERTY_URL)
    Path("statbel-wages.json").write_bytes(wage_bytes)
    Path("statbel-silc-sdg.zip").write_bytes(poverty_bytes)

    wage = json.loads(wage_bytes)
    wage_facts = wage.get("facts", [])
    wage_report = {
        "url": WAGE_URL,
        "rows": len(wage_facts),
        "first": wage_facts[:3],
        "last": wage_facts[-9:],
        "fields": list(wage_facts[0]) if wage_facts else [],
    }

    poverty_report = {"url": POVERTY_URL, "bytes": len(poverty_bytes), "files": []}
    with zipfile.ZipFile(io.BytesIO(poverty_bytes)) as archive:
        for name in archive.namelist():
            raw = archive.read(name)
            item = {"name": name, "bytes": len(raw)}
            if name.lower().endswith((".txt", ".csv", ".tsv")):
                content = raw.decode("utf-8-sig", errors="replace")
                lines = content.splitlines()
                item["lineCount"] = len(lines)
                item["firstLines"] = lines[:20]
                if lines:
                    delimiter = "|" if lines[0].count("|") >= max(lines[0].count(";"), lines[0].count("\t")) else (";" if lines[0].count(";") >= lines[0].count("\t") else "\t")
                    rows = list(csv.DictReader(io.StringIO(content), delimiter=delimiter))
                    item["delimiter"] = repr(delimiter)
                    item["columns"] = list(rows[0]) if rows else []
                    item["rowCount"] = len(rows)
                    for column in item["columns"]:
                        if any(word in column.lower() for word in ("year", "region", "indicator", "geo", "sex", "age", "measure", "value", "unit", "code")):
                            values = Counter(row.get(column, "") for row in rows)
                            item.setdefault("dimensions", {})[column] = {
                                "count": len(values),
                                "values": [{"value": key, "rows": count} for key, count in values.most_common(100)],
                            }
            poverty_report["files"].append(item)

    report = {"wages": wage_report, "poverty": poverty_report}
    Path("statbel-wages-poverty-probe.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
