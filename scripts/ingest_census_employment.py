#!/usr/bin/env python3
"""Import Statbel Census 2021 labour-market counts and derive municipal rates."""
from __future__ import annotations

import json
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
OUTPUT_PATH = ROOT / "src/data/generated/census-labour-market-2021.json"
WORKBOOK_URL = "https://statbel.fgov.be/sites/default/files/files/documents/Census2021/T01_CAS_AGE_BE_NL.XLSX"
WORKBOOK_PATH = ROOT / ".census-import/T01_CAS_AGE_BE_NL.xlsx"
REFNIS_URL = "https://statbel.fgov.be/sites/default/files/files/opendata/REFNIS%20code/TU_COM_REFNIS-20250101.xlsx"
REFNIS_PATH = ROOT / ".census-import/TU_COM_REFNIS-20250101.xlsx"
SOURCE_PAGE = "https://statbel.fgov.be/nl/themas/census/arbeidsmarkt/situatie-op-de-arbeidsmarkt-werkgelegenheid-en-werkloosheid"
REFERENCE_DATE = date(2021, 1, 1)

# Official Statbel crosswalk for the 2024/2025 municipal mergers.
MERGER_TO_CURRENT = {
    "82003": "82039", "82005": "82039",
    "11002": "11002", "11007": "11002",
    "23023": "23106", "23024": "23106", "23032": "23106",
    "37012": "37021", "37018": "37021",
    "37007": "37022", "37015": "37022",
    "44012": "44086", "44048": "44086",
    "44034": "44087", "44073": "44087",
    "46014": "46029", "44045": "46029",
    "44040": "44088", "44043": "44088",
    "46003": "46030", "46013": "46030", "11056": "46030",
    "73006": "73110", "73032": "73110",
    "73009": "73111", "73083": "73111",
    "71069": "71071", "71057": "71071",
    "71022": "71072", "73040": "71072",
}


def download(url: str, target: Path) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
    with urllib.request.urlopen(request, timeout=180) as response:
        if response.status != 200:
            raise SystemExit(f"Download returned HTTP {response.status}: {url}")
        payload = response.read()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    return payload


def parse_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Unknown REFNIS date value: {value!r}")


def current_source_codes(refnis_path: Path) -> set[str]:
    workbook = load_workbook(refnis_path, read_only=True, data_only=True)
    sheet = workbook["TU_COM_REFNIS"]
    codes = set()
    for row in sheet.iter_rows(min_row=2, values_only=True):
        level, code, _parent, _de, _fr, _nl, start, end = row[:8]
        if str(level) == "4" and code and parse_date(start) <= REFERENCE_DATE <= parse_date(end):
            codes.add(str(code).zfill(5))
    workbook.close()
    if len(codes) != 581:
        raise SystemExit(f"Expected 581 municipality codes valid on 2021-01-01, found {len(codes)}")
    return codes


def parse_age_sheet(sheet, expected_codes: set[str]) -> dict[str, dict[str, int]]:
    rows: dict[str, dict[str, int]] = {}
    current_code: str | None = None
    for row in sheet.iter_rows(min_row=6, values_only=True):
        raw_code, _place, sex = row[:3]
        if raw_code:
            current_code = str(raw_code).zfill(5)
        if sex != "Totaal" or not current_code or current_code not in expected_codes:
            continue
        if current_code in rows:
            raise SystemExit(f"Duplicate total row for municipality {current_code} in {sheet.title}")
        active, employed, unemployed, inactive = (int(row[i] or 0) for i in (3, 4, 5, 6))
        total = int(row[10] or 0)
        if active != employed + unemployed:
            raise SystemExit(f"{sheet.title} {current_code}: active population does not equal employed + unemployed")
        if total != active + inactive:
            raise SystemExit(f"{sheet.title} {current_code}: total population does not equal active + inactive")
        if total <= 0 or employed < 0 or unemployed < 0 or inactive < 0:
            raise SystemExit(f"{sheet.title} {current_code}: invalid population counts")
        rows[current_code] = {
            "totalPopulation": total,
            "activePopulation": active,
            "employedPopulation": employed,
            "unemployedPopulation": unemployed,
            "inactivePopulation": inactive,
        }
    if set(rows) != expected_codes:
        missing = sorted(expected_codes - set(rows))
        extra = sorted(set(rows) - expected_codes)
        raise SystemExit(f"{sheet.title}: expected all 581 municipalities; missing={missing[:10]}, extra={extra[:10]}")
    return rows


def aggregate_to_current(
    source: dict[str, dict[str, int]],
    current_by_id: dict[str, Any],
    age_label: str,
) -> dict[str, dict[str, Any]]:
    aggregates: dict[str, dict[str, int]] = {}
    source_counts: dict[str, int] = {}
    for old_code, counts in source.items():
        current_code = MERGER_TO_CURRENT.get(old_code, old_code)
        if current_code not in current_by_id:
            raise SystemExit(f"{age_label}: old NIS {old_code} maps to unknown current NIS {current_code}")
        target = aggregates.setdefault(current_code, {
            "totalPopulation": 0,
            "activePopulation": 0,
            "employedPopulation": 0,
            "unemployedPopulation": 0,
            "inactivePopulation": 0,
        })
        for key, value in counts.items():
            target[key] += value
        source_counts[current_code] = source_counts.get(current_code, 0) + 1

    if set(aggregates) != set(current_by_id) or len(aggregates) != 565:
        raise SystemExit(f"{age_label}: aggregation did not produce all 565 current municipalities")

    result = {}
    for code, counts in aggregates.items():
        total = counts["totalPopulation"]
        active = counts["activePopulation"]
        employed = counts["employedPopulation"]
        unemployed = counts["unemployedPopulation"]
        result[code] = {
            **counts,
            "employmentRate": round(employed / total * 100, 2),
            "unemploymentRate": round(unemployed / active * 100, 2) if active else None,
            "activityRate": round(active / total * 100, 2),
            "sourceMunicipalityCount": source_counts[code],
        }
    return result


def main() -> None:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    current_by_id = {str(item["id"]).zfill(5): item for item in municipalities}
    if len(current_by_id) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(current_by_id)}")

    workbook_bytes = download(WORKBOOK_URL, WORKBOOK_PATH)
    refnis_bytes = download(REFNIS_URL, REFNIS_PATH)
    source_codes = current_source_codes(REFNIS_PATH)

    workbook = load_workbook(WORKBOOK_PATH, read_only=True, data_only=True)
    sheet_15_64 = workbook["CENSUS_T01_2021_BE_CAS1564_2021"]
    sheet_20_64 = workbook["CENSUS_T01_2021_BE_CAS2064_2021"]
    raw_15_64 = parse_age_sheet(sheet_15_64, source_codes)
    raw_20_64 = parse_age_sheet(sheet_20_64, source_codes)
    workbook.close()

    data_15_64 = aggregate_to_current(raw_15_64, current_by_id, "15-64")
    data_20_64 = aggregate_to_current(raw_20_64, current_by_id, "20-64")

    rows = []
    for code, municipality in sorted(current_by_id.items()):
        rows.append({
            "id": code,
            "name": municipality["name"],
            "age15to64": data_15_64[code],
            "age20to64": data_20_64[code],
        })

    result = {
        "metadata": {
            "datasetId": "statbel-census-labour-2021",
            "title": "Statbel Census 2021 arbeidsmarktsituatie per huidige gemeente",
            "publisher": "Statbel",
            "sourcePage": SOURCE_PAGE,
            "downloadUrl": WORKBOOK_URL,
            "license": "Statbel Open Data: free reuse for commercial and non-commercial purposes.",
            "referenceDate": "2021-01-01",
            "employmentReferencePeriod": "Last week of 2020",
            "sourceMunicipalityCount": len(source_codes),
            "currentMunicipalityCount": len(rows),
            "ageGroups": ["15-64", "20-64"],
            "method": "Employment rate = employed population / total population in the age group. Unemployment rate = unemployed population / active population. Activity rate = active population / total population. Counts are summed across source municipalities before rates are calculated for current municipalities.",
            "caveats": "Census 2021 is an administrative-register snapshot, not the Labour Force Survey (EAK). Its methodology differs from EAK and the 2011 Census; use it as a 2021 municipal snapshot, not as a directly comparable annual time series. The 2021 source municipality codes are harmonised to the current 565 municipalities using Statbel's official municipal-merger crosswalk.",
            "refnisFile": REFNIS_URL,
            "workbookBytes": len(workbook_bytes),
            "refnisBytes": len(refnis_bytes),
            "recordCount": len(rows),
            "retrievedAt": datetime.now(timezone.utc).isoformat(),
        },
        "municipalities": rows,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Validated 581 source municipalities → {len(rows)} current municipalities.")
    print(f"Output: {OUTPUT_PATH.relative_to(ROOT)} ({OUTPUT_PATH.stat().st_size:,} bytes)")
    print(f"Workbook: {len(workbook_bytes):,} bytes; REFNIS: {len(refnis_bytes):,} bytes")
    for path in ROOT.joinpath(".census-import").glob("*"):
        path.unlink(missing_ok=True)
    ROOT.joinpath(".census-import").rmdir()


if __name__ == "__main__":
    main()
