#!/usr/bin/env python3
"""Import Statbel cadastral land occupancy for current municipalities, 2018–2026."""
from __future__ import annotations

import csv
import json
import re
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import unicodedata

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src/data/generated/statbel-cadastral-land-area-2018-2026.json"
TMP = Path("/tmp/statbel-cadastral-land-area")
WORKBOOK_URL = (
    "https://statbel.fgov.be/sites/default/files/files/documents/"
    "Bouwen%20%26%20wonen/2.6%20Bodembezetting%20volgens%20het%20Kadasterregister/"
    "Bodembezetting%20volgens%20het%20Kadaster%20opp%20per%20gemeente.xlsx"
)
STATBEL_PAGE_URL = "https://statbel.fgov.be/nl/themas/bouwen-wonen/bodembezetting-volgens-het-kadasterregister"
PROVINCE_VIEW_ID = "a9d38c56-1d35-4d18-b1cc-00a43b17dfe7"
REGION_VIEW_ID = "98d704f1-0a0a-40ee-8945-dd5453eddd7c"
BESTAT_BASE = "https://bestat.statbel.fgov.be/bestat"
PROVINCE_CSV_URL = f"{BESTAT_BASE}/api/views/{PROVINCE_VIEW_ID}/result/CSV"
REGION_CSV_URL = f"{BESTAT_BASE}/api/views/{REGION_VIEW_ID}/result/CSV"
PROVINCE_METADATA_URL = f"{BESTAT_BASE}/api/views/{PROVINCE_VIEW_ID}"
REGION_METADATA_URL = f"{BESTAT_BASE}/api/views/{REGION_VIEW_ID}"

IMPORTED_YEARS = list(range(2018, 2027))
GERMAN_COMMUNITY_CODES = {"63001", "63012", "63013", "63023", "63040", "63048", "63061", "63067", "63087"}
UNBUILT_CHILDREN = ("1AE", "1BC", "1DI", "1F", "1G", "1H", "1J", "1K", "1L", "1MNOP")
BUILT_CHILDREN = ("2A1A2", "2B", "2C", "2DEF", "2G", "2H", "2I", "2JK", "2L", "2M", "2N", "2O", "2P", "2Q", "2RST")
TOTAL_CATEGORIES = {"1TOT", "2TOT", "3TOT", "4TOT", "5TOT", "6TOT"}
RECONCILED_CATEGORIES = {"1TOT", "2TOT", "4TOT", "5TOT", "6TOT"}

CATEGORY_GROUPS = {
    "1TOT": "unbuilt-total",
    "2TOT": "built-total",
    "3TOT": "non-standardised",
    "4TOT": "cadastral-total",
    "5TOT": "non-cadastral-total",
    "6TOT": "administrative-total",
}

def download(url: str, filename: str, min_size: int = 1000) -> Path:
    TMP.mkdir(parents=True, exist_ok=True)
    path = TMP / filename
    request = urllib.request.Request(url, headers={
        "User-Agent": "Belgium-Data-Atlas-Statbel-Importer/1.0",
        "Accept": "*/*",
    })
    with urllib.request.urlopen(request, timeout=180) as response, path.open("wb") as output:
        output.write(response.read())
    if path.stat().st_size < min_size:
        raise RuntimeError(f"Unexpectedly small Statbel download: {filename} ({path.stat().st_size} bytes)")
    return path

def normalise(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or "").strip().casefold())
    return "".join(char for char in text if char.isalnum())

def as_number(value: Any) -> int | float | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        text = str(value).strip().replace(" ", "")
        if "," in text and "." in text:
            text = text.replace(".", "").replace(",", ".") if text.rfind(",") > text.rfind(".") else text.replace(",", "")
        elif "," in text:
            text = text.replace(",", ".")
        try:
            number = float(text)
        except ValueError:
            return None
    rounded = round(number, 6)
    return int(rounded) if rounded.is_integer() else rounded

def parse_csv(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8-sig")
    try:
        dialect = csv.Sniffer().sniff(text[:8192], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    return list(csv.DictReader(text.splitlines(), dialect=dialect))

def category_code(label: str) -> str | None:
    match = re.search(r"\(([0-9A-Z]+)\)", str(label))
    return match.group(1) if match else None

def source_publish_date(path: Path) -> str | None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    timestamp = payload.get("lastPublishDate")
    if not isinstance(timestamp, (int, float)):
        return None
    return datetime.fromtimestamp(timestamp / 1000, timezone.utc).date().isoformat()

def write_json(payload: dict[str, Any]) -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} bytes)")

def main() -> None:
    municipalities = json.loads((ROOT / "src/data/generated/municipalities.json").read_text(encoding="utf-8"))
    current_codes = {str(item["id"]).zfill(5) for item in municipalities}
    if len(current_codes) != 565:
        raise RuntimeError(f"Expected 565 current municipalities, found {len(current_codes)}")
    if not GERMAN_COMMUNITY_CODES.issubset(current_codes):
        raise RuntimeError("German-speaking Community codes do not match the current municipality catalogue")

    municipality_geo = {}
    for item in municipalities:
        code = str(item["id"]).zfill(5)
        municipality_geo[code] = {
            "name": item["name"],
            "province": item.get("province") or None,
            "region": item["region"],
        }

    workbook_path = download(WORKBOOK_URL, "cadastral-land-area.xlsx")
    province_csv_path = download(PROVINCE_CSV_URL, "province-aggregates.csv")
    region_csv_path = download(REGION_CSV_URL, "region-aggregates.csv")
    province_metadata_path = download(PROVINCE_METADATA_URL, "province-metadata.json", min_size=100)
    region_metadata_path = download(REGION_METADATA_URL, "region-metadata.json", min_size=100)
    source_updated_at = source_publish_date(province_metadata_path)
    region_updated_at = source_publish_date(region_metadata_path)
    if source_updated_at != region_updated_at:
        raise RuntimeError(f"Province/region be.STAT publication dates differ: {source_updated_at} vs {region_updated_at}")

    wb = load_workbook(workbook_path, read_only=True, data_only=True)
    ws = wb["Per gemeente"] if "Per gemeente" in wb.sheetnames else wb.worksheets[0]
    year_row = next(ws.iter_rows(min_row=1, max_row=1, values_only=True))
    year_columns = {
        int(value): index
        for index, value in enumerate(year_row)
        if isinstance(value, (int, float)) and 1900 <= value <= 2100
    }
    source_years = sorted(year_columns)
    if not all(year in year_columns for year in IMPORTED_YEARS):
        raise RuntimeError(f"Missing one or more imported years: {IMPORTED_YEARS}; source has {source_years}")

    header = next(ws.iter_rows(min_row=2, max_row=2, values_only=True))
    code_index = next((index for index, value in enumerate(header) if normalise(value) == "refnis"), None)
    if code_index is None:
        raise RuntimeError("Could not find the REFNIS column in the municipal workbook")

    categories: dict[str, dict[str, Any]] = {}
    category_counts: Counter[str] = Counter()
    code_counts: Counter[str] = Counter()
    data: dict[str, dict[str, dict[str, list[int | float | None]]]] = defaultdict(lambda: defaultdict(dict))
    municipal_2026: dict[str, dict[str, float | None]] = defaultdict(dict)
    province_sums: dict[tuple[str, str], float] = defaultdict(float)
    region_sums: dict[tuple[str, str], float] = defaultdict(float)
    arithmetic_failures: list[dict[str, Any]] = []
    arithmetic_skipped = Counter()
    arithmetic_check_count = 0
    data_rows = 0

    for row in ws.iter_rows(min_row=3, values_only=True):
        raw_code = row[code_index] if len(row) > code_index else None
        if raw_code is None:
            continue
        code_text = str(int(raw_code)) if isinstance(raw_code, float) and raw_code.is_integer() else str(raw_code).strip()
        code_text = code_text[:-2] if code_text.endswith(".0") else code_text
        if not code_text.isdigit() or len(code_text) > 5:
            continue
        code = code_text.zfill(5)
        if code not in current_codes:
            raise RuntimeError(f"Unexpected municipality REFNIS code in workbook: {code}")
        category = str(row[2]).strip()
        source_label = str(row[3]).strip()
        if not category or not source_label:
            raise RuntimeError(f"Missing category code/label for municipality {code}")
        group = CATEGORY_GROUPS.get(category, "unbuilt" if category.startswith("1") else "built" if category.startswith("2") else "other")
        categories[category] = {
            "sourceLabel": source_label,
            "group": group,
            "parent": "1TOT" if category.startswith("1") and category != "1TOT" else "2TOT" if category.startswith("2") and category != "2TOT" else None,
            "isTotal": category in TOTAL_CATEGORIES,
        }
        category_counts[category] += 1
        code_counts[code] += 1
        data_rows += 1

        for year in IMPORTED_YEARS:
            start = year_columns[year]
            values = [as_number(row[start + offset] if len(row) > start + offset else None) for offset in range(5)]
            data[code][str(year)][category] = values
            if year == 2026:
                municipal_2026[code][category] = values[3]
                if isinstance(values[3], (int, float)):
                    meta = municipality_geo[code]
                    region_name = {
                        "Vlaanderen": "Vlaams Gewest",
                        "Wallonië": "Waals Gewest",
                        "Brussel": "Brussels Hoofdstedelijk Gewest",
                    }[meta["region"]]
                    if meta["province"]:
                        province_sums[(normalise(meta["province"]), category)] += float(values[3])
                    region_sums[(region_name, category)] += float(values[3])

    wb.close()

    if data_rows != 565 * 31:
        raise RuntimeError(f"Expected 17,515 municipal-category rows, found {data_rows}")
    if set(code_counts) != current_codes:
        raise RuntimeError(f"Municipality coverage mismatch: missing={sorted(current_codes - set(code_counts))}; unexpected={sorted(set(code_counts) - current_codes)}")
    if any(count != 31 for count in code_counts.values()):
        raise RuntimeError("At least one municipality does not have exactly 31 categories")
    if any(count != 565 for count in category_counts.values()) or len(categories) != 31:
        raise RuntimeError("Category coverage changed: expected 31 categories × 565 municipalities")

    for code in sorted(current_codes):
        for year in IMPORTED_YEARS:
            values_by_category = data[code][str(year)]
            def area(category_code: str) -> float | None:
                record = values_by_category.get(category_code)
                value = record[3] if record else None
                return float(value) if isinstance(value, (int, float)) else None
            checks = (
                ("unbuilt_subcategories", area("1TOT"), [area(key) for key in UNBUILT_CHILDREN]),
                ("built_subcategories", area("2TOT"), [area(key) for key in BUILT_CHILDREN]),
                ("cadastral_area", area("4TOT"), [area("1TOT"), area("2TOT")]),
                ("total_area", area("6TOT"), [area("4TOT"), area("5TOT")]),
            )
            for name, actual, parts in checks:
                if actual is None or any(part is None for part in parts):
                    if name in ("unbuilt_subcategories", "built_subcategories"):
                        arithmetic_skipped[name] += 1
                        continue  # Keep blank source categories null; do not infer zero.
                    arithmetic_failures.append({"municipality": code, "year": year, "check": name, "reason": "missing source value"})
                    continue
                arithmetic_check_count += 1
                expected = sum(float(part) for part in parts)
                if abs(actual - expected) > 0.001:
                    arithmetic_failures.append({"municipality": code, "year": year, "check": name, "actual": actual, "expected": expected})
    if arithmetic_failures:
        raise RuntimeError(f"Category arithmetic failed ({len(arithmetic_failures)}); sample={arithmetic_failures[:10]}")

    published: list[dict[str, Any]] = []
    for path, level, sums in (
        (province_csv_path, "province", province_sums),
        (region_csv_path, "region", region_sums),
    ):
        for row in parse_csv(path):
            if str(row.get("Jaar", "")).strip() != "2026":
                continue
            category = category_code(row.get("Rubrieken niveau 1", ""))
            if category not in RECONCILED_CATEGORIES:
                continue
            geography = row.get("Provincie", "") if level == "province" else row.get("Gewest", "")
            if level == "province":
                geography = str(geography or "").replace("Provincie", "").strip()
                if not geography:
                    continue
                key = (normalise(geography), category)
            else:
                key = (str(geography).strip(), category)
            value = as_number(row.get("Totale oppervlakte"))
            if value is None:
                continue
            calculated = sums.get(key)
            if calculated is None:
                raise RuntimeError(f"No municipal sum for {level} {geography} {category}")
            difference = float(calculated) - float(value)
            published.append({
                "level": level,
                "geography": geography,
                "category": category,
                "publishedAreaHa": value,
                "municipalSumAreaHa": round(calculated, 6),
                "differenceHa": round(difference, 6),
            })

    max_difference = max((abs(float(item["differenceHa"])) for item in published), default=0.0)
    if len(published) != 65 or max_difference > 0.001:
        raise RuntimeError(f"2026 province/region reconciliation failed: comparisons={len(published)}, max difference={max_difference} ha")

    missing_source_years = sorted(set(range(min(source_years), max(source_years) + 1)) - set(source_years))
    retrieved_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    metadata = {
        "title": "Bodembezetting volgens het Kadasterregister per gemeente",
        "sourcePageUrl": STATBEL_PAGE_URL,
        "sourceUrl": WORKBOOK_URL,
        "provinceAggregateUrl": f"{BESTAT_BASE}/crosstable.xhtml?view={PROVINCE_VIEW_ID}",
        "regionAggregateUrl": f"{BESTAT_BASE}/crosstable.xhtml?view={REGION_VIEW_ID}",
        "sourceUpdatedAt": source_updated_at,
        "sourceUpdateDetails": "be.STAT 2026-edition publication date; checked against the province and region aggregate views.",
        "retrievedAt": retrieved_at,
        "referenceYears": IMPORTED_YEARS,
        "sourceAvailableYears": source_years,
        "missingSourceYears": missing_source_years,
        "historicalYearsNotImported": [year for year in source_years if year < 2018],
        "methodologyBreakYear": 2018,
        "methodologyNote": "Through 2017, total administrative area is based on the historical cadastral register; from 2018 onward it is based on CADGIS. From 2018, the coastal strip between the sea wall and low-water line is included in non-cadastral area for ten coastal municipalities. Use 2018–2026 as the primary comparable annual series.",
        "interpretationNote": "Cadastral land occupancy is an administrative classification, not satellite-derived land cover or a direct measure of built footprint. Keep hectares, parcel counts and per-mille shares explicit.",
        "license": "Statbel Open Data; free commercial and non-commercial reuse with source attribution and notice of modifications.",
        "geographicLevels": ["municipality", "province", "region", "Belgium", "German-speaking Community (derived from nine municipalities)"],
        "measures": {
            "parcelCount": "Aantal percelen",
            "taxableAreaHa": "Belastbare oppervlakte (ha)",
            "nonTaxableAreaHa": "Niet-belastbare oppervlakte (ha)",
            "totalAreaHa": "Totale oppervlakte (ha)",
            "totalAreaPermille": "Totale oppervlakte (‰ van de gemeente)",
        },
        "categoryValidation": {
            "municipalities": len(code_counts),
            "categories": len(categories),
            "rows": data_rows,
            "rowsPerMunicipality": 31,
            "arithmeticChecks": arithmetic_check_count,
            "arithmeticSkippedDueToNullSourceValues": dict(arithmetic_skipped),
            "arithmeticFailures": len(arithmetic_failures),
        },
        "reconciliation2026": {
            "comparisons": len(published),
            "maxAbsoluteDifferenceHa": round(max_difference, 6),
            "toleranceHa": 0.001,
            "differences": published,
        },
    }

    payload = {
        "metadata": metadata,
        "years": IMPORTED_YEARS,
        "categories": categories,
        "municipalityGeo": municipality_geo,
        "data": {code: dict(sorted(years.items())) for code, years in sorted(data.items())},
    }
    write_json(payload)
    print(json.dumps({
        "output": str(OUT.relative_to(ROOT)),
        "sizeBytes": OUT.stat().st_size,
        "municipalities": len(code_counts),
        "categories": len(categories),
        "years": IMPORTED_YEARS,
        "sourceAvailableYears": source_years,
        "missingSourceYears": missing_source_years,
        "reconciliationComparisons": len(published),
        "maxAbsoluteDifferenceHa": round(max_difference, 6),
    }, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
