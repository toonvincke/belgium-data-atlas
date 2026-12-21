#!/usr/bin/env python3
"""Audit official Statbel housing workbooks; no production data is written."""
from __future__ import annotations

import argparse
import csv
import json
import runpy
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://statbel.fgov.be/sites/default/files/files/documents"
SOURCES = {
    "census_occupied_dwellings": f"{BASE}/Census2021/T04_OCS_BE_NL.XLSX",
    "census_building_type": f"{BASE}/Census2021/T04_TOB_BE_NL.XLSX",
    "census_ownership": f"{BASE}/Census2021/T04_OWS_BE_NL.XLSX",
    "census_construction_period": f"{BASE}/Census2021/T04_POC_BE_NL.XLSX",
    "census_bathing_facilities": f"{BASE}/Census2021/T04_BAT_BE_NL.XLSX",
    "census_room_density": f"{BASE}/Census2021/T04_DRM_BE_NL.XLSX",
    "census_occupants": f"{BASE}/Census2021/T04_NOC_BE_NL.XLSX",
    "census_number_of_rooms": f"{BASE}/Census2021/T04_NOR_BE_NL.XLSX",
    "census_heating_type": f"{BASE}/Census2021/T04_TOH_BE_NL.XLSX",
    "census_ownership_by_construction_period": f"{BASE}/Census2021/T04_OWS_POC_BE_NL.XLSX",
    "census_ownership_by_building_type": f"{BASE}/Census2021/T04_OWS_TOB_BE_NL.XLSX",
    "building_permits_monthly_2012_latest": "https://statbel.fgov.be/sites/default/files/files/documents/Bouwen%20%26%20wonen/2.4%20Bouwvergunningen/BV_tabmaand_EN.xlsx",
    "building_permits_annual_1996_latest": "https://statbel.fgov.be/sites/default/files/files/documents/Bouwen%20%26%20wonen/2.4%20Bouwvergunningen/BV_tabjaar_EN.xlsx",
    "building_permits_monthly_1996_2011_context": "https://statbel.fgov.be/sites/default/files/files/documents/Bouwen%20%26%20wonen/2.4%20Bouwvergunningen/BV_tabmaand_EN_1996-2011_BE-GW.xlsx",
    "real_estate_attached_semi_detached_prices": "https://bestat.statbel.fgov.be/bestat/api/views/ebb1c75a-bad0-4794-b5da-698c5c950103/result/CSV",
    "real_estate_detached_prices": "https://bestat.statbel.fgov.be/bestat/api/views/fa9b51ee-1887-43a7-8954-96a5c73425b5/result/CSV",
    "real_estate_apartment_prices": "https://bestat.statbel.fgov.be/bestat/api/views/cdca21fd-2a16-44d8-ba60-7cd8f160defc/result/CSV",
    "real_estate_open_data_2010_2024": "https://statbel.fgov.be/sites/default/files/files/opendata/immo/vastgoed_2010_9999.xlsx",
    "real_estate_transactions_quarterly_municipality": "https://statbel.fgov.be/sites/default/files/files/documents/Bouwen%20%26%20wonen/2.1%20Vastgoedprijzen/NM/FR_immo_statbel_trimestre_par_commune.xlsx",
    "cadastral_building_stock_2025": "https://statbel.fgov.be/sites/default/files/files/opendata/Buildstock/building_stock_open_data_2025.xlsx",
    "bestat_views_catalogue": "https://bestat.statbel.fgov.be/bestat/api/views/",
    "bestat_datasources_catalogue": "https://bestat.statbel.fgov.be/bestat/api/datasources/",
    "bestat_attached_house_view_metadata": "https://bestat.statbel.fgov.be/bestat/api/views/ebb1c75a-bad0-4794-b5da-698c5c950103",
}
EXCLUDED_NON_MUNICIPAL_CODES = {"03001", "20001", "20002"}

def clean(value: Any):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)

def as_code(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, (int, float)) and float(value).is_integer():
        return str(int(value)).zfill(5)
    code = str(value).strip()
    if code.endswith(".0"):
        code = code[:-2]
    return code.zfill(5) if code.isdigit() else None

def load_crosswalk():
    namespace = runpy.run_path(str(ROOT / "scripts/ingest_statbel_population.py"))
    municipalities = json.loads((ROOT / "src/data/generated/municipalities.json").read_text(encoding="utf-8"))
    current_ids = {str(item["id"]).zfill(5) for item in municipalities}
    return current_ids, namespace["MAP_2018_TO_2019"], namespace["MAP_2019_TO_2025"]

def canonical_code(code: str, year: int, map_2018_to_2019, map_2019_to_2025):
    if year <= 2018:
        code = map_2018_to_2019.get(code, code)
    if year <= 2024:
        code = map_2019_to_2025.get(code, code)
    return code

def inspect_census_sheet(ws, current_ids, map_2018_to_2019, map_2019_to_2025):
    rows = list(ws.iter_rows(values_only=True))
    code_row_index = next((i for i, row in enumerate(rows) if any(str(v).strip() == "CODE-NIS" for v in row if v is not None)), None)
    if code_row_index is None:
        return None
    code_col = next(i for i, value in enumerate(rows[code_row_index]) if str(value).strip() == "CODE-NIS")
    header_candidates = rows[max(0, code_row_index - 3):code_row_index]
    total_col = None
    for row in reversed(header_candidates):
        for i, value in enumerate(row):
            if str(value).strip().lower() == "totaal":
                total_col = i
                break
        if total_col is not None:
            break
    year = 2011 if "2011" in ws.title or "_11_" in ws.title else 2021
    source_codes = []
    current_values = defaultdict(int)
    belgium_total = None
    for row in rows[code_row_index + 1:]:
        code = as_code(row[code_col] if len(row) > code_col else None)
        if not code:
            continue
        if code == "01000" and total_col is not None and len(row) > total_col:
            value = row[total_col]
            belgium_total = int(value) if isinstance(value, (int, float)) else None
        if len(code) != 5 or code.endswith("000") or code in EXCLUDED_NON_MUNICIPAL_CODES:
            continue
        source_codes.append(code)
        target = canonical_code(code, year, map_2018_to_2019, map_2019_to_2025)
        if target not in current_ids:
            continue
        if total_col is not None and len(row) > total_col:
            value = row[total_col]
            if isinstance(value, (int, float)):
                current_values[target] += int(value)
    unique_source = set(source_codes)
    duplicates = sorted(code for code, count in Counter(source_codes).items() if count > 1)
    result = {
        "reference_year": year,
        "source_municipality_rows": len(source_codes),
        "unique_source_municipalities": len(unique_source),
        "duplicate_source_codes": duplicates[:20],
        "harmonised_municipalities": len(current_values) if total_col is not None else None,
        "missing_current_codes": sorted(current_ids - set(current_values))[:30] if total_col is not None else None,
        "unexpected_source_codes": sorted({canonical_code(c, year, map_2018_to_2019, map_2019_to_2025) for c in unique_source} - current_ids)[:30],
        "total_column": total_col,
        "municipal_sum": sum(current_values.values()) if total_col is not None else None,
        "belgium_total": belgium_total,
        "difference": (sum(current_values.values()) - belgium_total) if total_col is not None and belgium_total is not None else None,
    }
    return result

def inspect_permit_sheet(ws, current_ids, map_2018_to_2019, map_2019_to_2025):
    rows = list(ws.iter_rows(values_only=True))
    header_index = next((i for i, row in enumerate(rows) if any(str(v).strip().lower() == "refnis" for v in row if v is not None)), None)
    if header_index is None:
        return None
    headers = [str(v).strip() if v is not None else "" for v in rows[header_index]]
    code_col = next(i for i, value in enumerate(headers) if value.lower() == "refnis")
    year_col = next(i for i, value in enumerate(headers) if value.lower() == "year")
    month_col = next((i for i, value in enumerate(headers) if value.lower() == "month"), None)
    by_year = defaultdict(list)
    duplicates = Counter()
    for row in rows[header_index + 1:]:
        code = as_code(row[code_col] if len(row) > code_col else None)
        year = row[year_col] if len(row) > year_col else None
        if not code or not isinstance(year, (int, float)) or len(code) != 5 or code.endswith("000"):
            continue
        year = int(year)
        if code in EXCLUDED_NON_MUNICIPAL_CODES:
            continue
        target = canonical_code(code, year, map_2018_to_2019, map_2019_to_2025)
        if target not in current_ids:
            continue
        month = int(row[month_col]) if month_col is not None and len(row) > month_col and isinstance(row[month_col], (int, float)) else None
        key = (target, year, month)
        duplicates[key] += 1
        by_year[year].append((target, month))
    year_summary = {}
    for year, entries in sorted(by_year.items()):
        ids = {code for code, _ in entries}
        year_summary[str(year)] = {
            "rows": len(entries),
            "harmonised_municipalities": len(ids),
            "missing_current_codes": sorted(current_ids - ids)[:30],
            "duplicate_keys": sum(1 for count in duplicates.values() if count > 1),
        }
    return {
        "headers": headers,
        "year_count": len(year_summary),
        "years": year_summary,
    }

def inspect_json(path: Path, key: str):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    def find_records(value):
        if isinstance(value, list):
            return value
        if isinstance(value, dict):
            for item in value.values():
                found = find_records(item)
                if found is not None:
                    return found
        return None
    records = find_records(data)
    if records is not None:
        terms = ("real estate", "vastgoed", "immo", "median price", "median price", "immobilier", "maison", "appartement")
        matches = [item for item in records if any(term in json.dumps(item, ensure_ascii=False).lower() for term in terms)]
        return {
            "top_level_type": type(data).__name__,
            "record_count": len(records),
            "record_keys": sorted(records[0].keys()) if records and isinstance(records[0], dict) else [],
            "matching_records": matches[:100],
        }
    if isinstance(data, dict):
        return {"top_level_type": "object", "keys": sorted(data.keys()), "preview": str(data)[:12000]}
    return {"top_level_type": type(data).__name__, "preview": str(data)[:12000]}

def inspect_csv(path: Path):
    raw = path.read_text(encoding="utf-8-sig")
    sample = raw[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=";,\\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(raw.splitlines(), dialect=dialect)
    rows = list(reader)
    fields = reader.fieldnames or []
    code_fields = [field for field in fields if any(token in field.lower() for token in ("nis", "code", "refnis"))]
    municipality_codes = set()
    for row in rows:
        for field in code_fields:
            code = as_code(row.get(field))
            if code and len(code) == 5 and not code.endswith("000") and code not in EXCLUDED_NON_MUNICIPAL_CODES:
                municipality_codes.add(code)
    return {
        "row_count": len(rows),
        "columns": fields,
        "possible_geography_code_columns": code_fields,
        "unique_municipality_like_codes": len(municipality_codes),
        "municipality_code_sample": sorted(municipality_codes)[:25],
        "preview": [{k: clean(v) for k, v in row.items()} for row in rows[:12]],
    }

def inspect_workbook(path: Path, key: str, current_ids, map_2018_to_2019, map_2019_to_2025):
    wb = load_workbook(path, read_only=True, data_only=True)
    sheets = []
    for ws in wb.worksheets:
        preview = []
        for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row or 1, 18), max_col=min(ws.max_column or 1, 16), values_only=True):
            values = [clean(v) for v in row]
            while values and values[-1] is None:
                values.pop()
            if any(v is not None for v in values):
                preview.append(values)
        sheet = {
            "name": ws.title,
            "max_row": ws.max_row,
            "max_column": ws.max_column,
            "preview": preview,
        }
        if key.startswith("census_") and ws.title.startswith("CENSUS_"):
            check = inspect_census_sheet(ws, current_ids, map_2018_to_2019, map_2019_to_2025)
            if check:
                sheet["geography_check"] = check
        if key.startswith("building_permits") and ws.title.lower() == "municipalities":
            check = inspect_permit_sheet(ws, current_ids, map_2018_to_2019, map_2019_to_2025)
            if check:
                sheet["geography_check"] = check
        sheets.append(sheet)
    wb.close()
    return {"sheet_count": len(sheets), "sheets": sheets}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="housing-source-probe.json")
    parser.add_argument("--download-dir", default="/tmp/statbel-housing-probe")
    args = parser.parse_args()
    current_ids, map_2018_to_2019, map_2019_to_2025 = load_crosswalk()
    if len(current_ids) != 565:
        raise SystemExit(f"Expected 565 current municipality codes, found {len(current_ids)}")
    download_dir = Path(args.download_dir)
    download_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "probe": "Statbel housing and real estate source audit",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "current_municipality_count": len(current_ids),
        "sources": {},
    }
    successes = 0
    for key, url in SOURCES.items():
        record = {"url": url}
        extension = ".json" if key.startswith("bestat_") else ".csv" if key in {"real_estate_attached_semi_detached_prices", "real_estate_detached_prices", "real_estate_apartment_prices"} else ".xlsx"
        target = download_dir / f"{key}{extension}"
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "BelgiumInsight-Statbel-Source-Audit/1.0"})
            with urllib.request.urlopen(request, timeout=90) as response, target.open("wb") as output:
                output.write(response.read())
                record["http_status"] = response.status
                record["bytes"] = target.stat().st_size
            if target.stat().st_size < 1000:
                raise ValueError(f"download unexpectedly small ({target.stat().st_size} bytes)")
            if extension == ".csv":
                record.update(inspect_csv(target))
            elif extension == ".json":
                record.update(inspect_json(target, key))
            else:
                record.update(inspect_workbook(target, key, current_ids, map_2018_to_2019, map_2019_to_2025))
            record["status"] = "inspected"
            successes += 1
            detail = f"{record['sheet_count']} sheets" if "sheet_count" in record else f"{record['row_count']} rows"
            print(f"OK {key}: {record['bytes']} bytes, {detail}")
        except Exception as exc:
            record["status"] = "error"
            record["error"] = f"{type(exc).__name__}: {exc}"
            print(f"ERROR {key}: {record['error']}", file=sys.stderr)
        report["sources"][key] = record
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Inspected {successes}/{len(SOURCES)} workbooks; report: {args.output}")
    return 0 if successes else 1

if __name__ == "__main__":
    raise SystemExit(main())
