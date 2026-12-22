#!/usr/bin/env python3
"""Read-only validation of Statbel's municipal establishment-unit cube."""
from __future__ import annotations

import json
import re
import unicodedata
from io import StringIO
from pathlib import Path

import pandas as pd
import requests

VIEW_ID = "0b17c2e0-355e-4ae9-b78c-4179ba6761de"
BASE = "https://bestat.statbel.fgov.be/bestat"
OUT = Path("statbel-establishment-units-probe")
OUT.mkdir(exist_ok=True)
session = requests.Session()
session.headers.update({
    "User-Agent": "BelgiumInsight-Statbel-Establishment-Probe/1.0",
    "Accept": "text/html,application/json,text/csv,*/*",
})

def norm(value):
    text = unicodedata.normalize("NFKD", str(value)).casefold()
    return "".join(ch for ch in text if ch.isalnum())

report = {
    "publisher": "Statbel be.STAT / DataLab",
    "view_id": VIEW_ID,
    "source_page": f"{BASE}/crosstable.xhtml?view={VIEW_ID}",
    "metadata_url": f"{BASE}/api/views/{VIEW_ID}",
    "csv_url": f"{BASE}/api/views/{VIEW_ID}/result/CSV",
    "json_url": f"{BASE}/api/views/{VIEW_ID}/result/JSON",
    "warnings": [
        "DataLab establishment-unit statistics are experimental and are not interchangeable with legal enterprises or jobs.",
        "The indexed municipal view currently shows Q4 2024; do not assume newer quarters or annual frequency.",
        "Keep NACE-BEL 2008 classification and the source's statistical-unit definition explicit.",
    ],
}
urls = {
    "page": report["source_page"],
    "metadata": report["metadata_url"],
    "csv": report["csv_url"],
    "json": report["json_url"],
}
responses = {}
for key, url in urls.items():
    try:
        response = session.get(url, timeout=90)
        path = OUT / f"{key}.{ 'html' if key == 'page' else 'json' if key in ('metadata','json') else 'csv' }"
        path.write_bytes(response.content)
        responses[key] = {
            "status": response.status_code,
            "url": response.url,
            "content_type": response.headers.get("content-type"),
            "bytes": len(response.content),
            "preview": response.text[:1200],
        }
        if response.status_code != 200:
            report.setdefault("errors", []).append(f"{key}: HTTP {response.status_code}")
    except Exception as exc:
        responses[key] = {"error": repr(exc)}
report["responses"] = responses

municipalities = json.loads(Path("src/data/generated/municipalities.json").read_text(encoding="utf-8"))
current = {norm(item["name"]): item for item in municipalities}
report["reference_municipality_count"] = len(current)

try:
    page = responses.get("page", {})
    if page.get("status") == 200:
        html = (OUT / "page.html").read_text(encoding="utf-8", errors="replace")
        tables = pd.read_html(StringIO(html), thousands=".", decimal=",")
        report["html_tables"] = []
        for index, frame in enumerate(tables):
            columns = [" | ".join(str(part) for part in col if str(part) != "nan") if isinstance(col, tuple) else str(col) for col in frame.columns]
            record = {"index": index, "shape": list(frame.shape), "columns": columns, "sample": frame.head(8).fillna("").astype(str).to_dict(orient="records")}
            report["html_tables"].append(record)
            frame.to_csv(OUT / f"table-{index}.csv", index=False)
            municipality_column = next((i for i, label in enumerate(columns) if "gemeente" in norm(label) or "municipality" in norm(label)), None)
            if municipality_column is not None:
                names = [norm(value) for value in frame.iloc[:, municipality_column].dropna().tolist()]
                matched = sorted({name for name in names if name in current})
                report["municipal_table"] = {
                    "table_index": index,
                    "municipality_column": columns[municipality_column],
                    "matched_unique_municipalities": len(matched),
                    "missing_municipalities": sorted(set(current) - set(matched)),
                    "unmatched_source_names": sorted({str(value) for value in frame.iloc[:, municipality_column].dropna().tolist() if norm(value) not in current})[:80],
                }
                break
except Exception as exc:
    report.setdefault("errors", []).append(f"HTML table parsing: {exc!r}")

try:
    csv_path = OUT / "csv.csv"
    if csv_path.exists() and csv_path.stat().st_size:
        frame = pd.read_csv(csv_path, sep=None, engine="python")
        report["csv_parse"] = {
            "shape": list(frame.shape),
            "columns": [str(c) for c in frame.columns],
            "sample": frame.head(10).fillna("").astype(str).to_dict(orient="records"),
        }
except Exception as exc:
    report.setdefault("errors", []).append(f"CSV parsing: {exc!r}")

(OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "responses": {key: value.get("status", value.get("error")) for key, value in responses.items()},
    "reference_municipalities": report["reference_municipality_count"],
    "municipal_table": report.get("municipal_table"),
    "errors": report.get("errors", []),
    "artifact": str(OUT),
}, ensure_ascii=False, indent=2))
