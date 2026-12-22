#!/usr/bin/env python3
"""Read-only discovery probe for Statbel tourist-accommodation capacity data.

The official metadata identifies municipality (REFNIS), month, establishment
count, daily/monthly bed capacity and accommodation type. This script resolves
whether a corresponding public be.STAT datasource/view and export are exposed.
It does not modify application data.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import requests

BASE = "https://bestat.statbel.fgov.be/bestat"
OUT = Path("statbel-tourism-capacity-probe")
OUT.mkdir(exist_ok=True)
HEADERS = {
    "User-Agent": "BelgiumInsight-Statbel-Tourism-Capacity-Probe/1.0",
    "Accept": "application/json,text/csv,text/html,*/*",
}
TERMS = (
    "touris", "hotel", "accommodation", "hébergement", "logies",
    "capac", "bed places", "places-lits", "vestigingen",
)
session = requests.Session()
session.headers.update(HEADERS)


def fetch_json(label: str, url: str) -> tuple[Any | None, dict[str, Any]]:
    try:
        response = session.get(url, timeout=90)
        record = {
            "url": response.url,
            "status": response.status_code,
            "content_type": response.headers.get("content-type"),
            "bytes": len(response.content),
        }
        (OUT / f"{label}.json").write_bytes(response.content)
        if response.status_code != 200:
            record["preview"] = response.text[:1200]
            return None, record
        try:
            return response.json(), record
        except ValueError:
            record["error"] = "Response was not valid JSON"
            record["preview"] = response.text[:1200]
            return None, record
    except Exception as exc:
        return None, {"url": url, "error": repr(exc)}


def flatten_records(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    if isinstance(value, dict):
        for key in ("datasources", "views", "items", "results", "data", "content"):
            child = value.get(key)
            if isinstance(child, list):
                return [item for item in child if isinstance(item, dict)]
        nested = []
        for child in value.values():
            if isinstance(child, list):
                nested.extend(item for item in child if isinstance(item, dict))
        return nested
    return []


def searchable(record: dict[str, Any]) -> str:
    return json.dumps(record, ensure_ascii=False, default=str).casefold()


def matches(record: dict[str, Any]) -> bool:
    haystack = searchable(record)
    return any(term in haystack for term in TERMS)


def record_id(record: dict[str, Any]) -> str | None:
    for key in ("id", "viewId", "view_id", "datasourceId", "datasource_id"):
        value = record.get(key)
        if isinstance(value, str) and re.fullmatch(r"[0-9a-fA-F-]{20,}", value):
            return value
    return None


report: dict[str, Any] = {
    "publisher": "Statbel be.STAT",
    "statbel_product_code": "INVS-5006050",
    "metadata_reference": "https://statbel.fgov.be/sites/default/files/files/metadata/T8.STAT_DTST_41.CTAC_ORG_1.DIFF_LVL_1.NL.pdf",
    "metadata_claims_to_verify": {
        "geography": "Municipality (REFNIS)",
        "periodicity": "Monthly",
        "first_reference_period": "2004",
        "variables": [
            "Number of establishments",
            "Daily bed capacity",
            "Monthly capacity (beds multiplied by days available)",
            "Accommodation type (NACEBEL)",
        ],
    },
    "requests": {},
    "datasource_candidates": [],
    "view_candidates": [],
    "candidate_exports": [],
    "conclusion": "not_resolved",
}

datasources, report["requests"]["datasources"] = fetch_json(
    "datasources-index", f"{BASE}/api/datasources/"
)
views, report["requests"]["views"] = fetch_json(
    "views-index", f"{BASE}/api/views/"
)

datasource_records = flatten_records(datasources)
view_records = flatten_records(views)
report["datasource_index_record_count"] = len(datasource_records)
report["view_index_record_count"] = len(view_records)
report["datasource_candidates"] = [
    item for item in datasource_records if matches(item)
]
report["view_candidates"] = [
    item for item in view_records if matches(item)
]

# If a matching datasource exists, also retain the exact metadata and export
# responses for its candidate views. The API index is treated as discovery only:
# no result is accepted as municipal data until the table dimensions are read.
candidate_ids = []
for item in report["view_candidates"]:
    identifier = record_id(item)
    if identifier and identifier not in candidate_ids:
        candidate_ids.append(identifier)

for identifier in candidate_ids[:20]:
    candidate = {"id": identifier, "requests": {}}
    for suffix in ("", "/result/CSV", "/result/JSON"):
        label = "metadata" if not suffix else suffix.strip("/").replace("/", "-").lower()
        url = f"{BASE}/api/views/{identifier}{suffix}"
        try:
            response = session.get(url, timeout=90)
            path = OUT / f"view-{identifier}-{label}.bin"
            path.write_bytes(response.content[:5_000_000])
            candidate["requests"][label] = {
                "url": response.url,
                "status": response.status_code,
                "content_type": response.headers.get("content-type"),
                "bytes": len(response.content),
                "saved_bytes": min(len(response.content), 5_000_000),
                "preview": response.text[:1800],
            }
        except Exception as exc:
            candidate["requests"][label] = {"url": url, "error": repr(exc)}
    report["candidate_exports"].append(candidate)

if report["view_candidates"] or report["datasource_candidates"]:
    report["conclusion"] = "candidate_found_needs_dimension_and_coverage_validation"
elif report["requests"]["datasources"].get("status") == 200 and report["requests"]["views"].get("status") == 200:
    report["conclusion"] = "no_matching_public_be_stat_index_record_found"
else:
    report["conclusion"] = "index_access_failed_or_unparseable"

(OUT / "report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps({
    "conclusion": report["conclusion"],
    "datasource_index_records": report["datasource_index_record_count"],
    "view_index_records": report["view_index_record_count"],
    "matching_datasources": len(report["datasource_candidates"]),
    "matching_views": len(report["view_candidates"]),
    "candidate_exports": len(report["candidate_exports"]),
    "requests": report["requests"],
    "artifact": str(OUT),
}, ensure_ascii=False, indent=2))
