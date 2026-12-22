#!/usr/bin/env python3
"""Probe and validate Statbel municipal household car-ownership workbooks."""
from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.request
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from probe_statbel_vehicle_fleet import MAP_2019_TO_2025  # noqa: E402

OUT_DIR = ROOT / "artifacts"
REPORT_PATH = OUT_DIR / "statbel-household-car-ownership-probe.json"
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
WORKBOOKS = {
    "municipal": {
        "sourcePageUrl": "https://statbel.fgov.be/nl/open-data/aantal-wagens-volgens-huishoudtype-gemeente",
        "url": (
            "https://statbel.fgov.be/sites/default/files/files/opendata/"
            "Aantal%20wagens%20volgens%20huishoudtype%20per%20gemeente/"
            "TF_CAR_HHTYPE_MUNTY.xlsx"
        ),
        "path": OUT_DIR / "TF_CAR_HHTYPE_MUNTY.xlsx",
    },
    "provincial": {
        "sourcePageUrl": "https://statbel.fgov.be/nl/open-data/aantal-wagens-volgens-huishoudtype-per-provincie",
        "url": (
            "https://statbel.fgov.be/sites/default/files/files/opendata/"
            "Aantal%20wagens%20per%20provincie/TF_CAR_HHTYPE_PROV.xlsx"
        ),
        "path": OUT_DIR / "TF_CAR_HHTYPE_PROV.xlsx",
    },
}

CAR_CATEGORIES = ["0", "1", "2", ">2"]
PROVINCE_CODE_BY_NAME = {
    "antwerpen": 10000,
    "vlaamsbrabant": 20001,
    "waalsbrabant": 20002,
    "westvlaanderen": 30000,
    "oostvlaanderen": 40000,
    "henegouwen": 50000,
    "luik": 60000,
    "limburg": 70000,
    "luxemburg": 80000,
    "namen": 90000,
    "brusselshoofdstedelijkgewest": 4000,
}
REGION_CODE_BY_NAME = {
    "vlaanderen": 2000,
    "walloni": 3000,
    "brussel": 4000,
}

def clean(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)

def normalise(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())

def code5(value: Any) -> str:
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    if not text.isdigit():
        raise RuntimeError(f"Invalid municipality NIS code: {value!r}")
    return text.zfill(5)

def integer(value: Any, label: str) -> int:
    if value is None or isinstance(value, bool):
        raise RuntimeError(f"Missing numeric value for {label}")
    if isinstance(value, float) and not value.is_integer():
        raise RuntimeError(f"Non-integer count for {label}: {value!r}")
    return int(value)

def car_category(value: Any) -> str:
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()

def read_sheet(path: Path) -> tuple[list[str], list[tuple[Any, ...]]]:
    workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
    sheet = workbook["données"]
    headers = [str(cell.value).strip().casefold() for cell in sheet[1]]
    rows = list(sheet.iter_rows(min_row=2, values_only=True))
    workbook.close()
    return headers, rows

def download_workbook(name: str, spec: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(
        spec["url"],
        headers={
            "User-Agent": "Belgium-Data-Atlas-Statbel-Household-Car-Probe/1.0",
            "Accept": "*/*",
            "Referer": spec["sourcePageUrl"],
        },
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        payload = response.read()
        metadata = {
            "httpStatus": getattr(response, "status", 200),
            "contentType": response.headers.get("Content-Type"),
            "contentLength": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    if len(payload) < 1000:
        raise RuntimeError(f"{name}: unexpectedly small download ({len(payload)} bytes)")
    spec["path"].write_bytes(payload)

    workbook = openpyxl.load_workbook(spec["path"], data_only=True, read_only=True)
    sheets = []
    for sheet in workbook.worksheets:
        preview = []
        nonempty_rows = 0
        for row_index, row in enumerate(sheet.iter_rows(values_only=True), start=1):
            values = [clean(value) for value in row]
            if any(value is not None for value in values):
                nonempty_rows += 1
                if len(preview) < 30:
                    preview.append({"row": row_index, "values": values})
        sheets.append({
            "name": sheet.title,
            "maxRow": sheet.max_row,
            "maxColumn": sheet.max_column,
            "nonemptyRows": nonempty_rows,
            "preview": preview,
        })
    sheet_names = workbook.sheetnames
    workbook.close()
    return {
        "sourcePageUrl": spec["sourcePageUrl"],
        "sourceUrl": spec["url"],
        "fileName": spec["path"].name,
        "download": metadata,
        "sheetNames": sheet_names,
        "sheets": sheets,
    }

def analyse() -> dict[str, Any]:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_meta = {code5(item["id"]): item for item in municipalities}
    current_codes = set(municipality_meta)
    if len(current_codes) != 565:
        raise RuntimeError(f"Expected 565 current municipalities, found {len(current_codes)}")

    province_by_municipality: dict[str, int] = {}
    region_by_municipality: dict[str, int] = {}
    for code, meta in municipality_meta.items():
        province_key = normalise(meta.get("province"))
        region_key = normalise(meta.get("region"))
        if province_key not in PROVINCE_CODE_BY_NAME or region_key not in REGION_CODE_BY_NAME:
            raise RuntimeError(f"Unmapped geography for {code}: {meta.get('province')} / {meta.get('region')}")
        province_by_municipality[code] = PROVINCE_CODE_BY_NAME[province_key]
        region_by_municipality[code] = REGION_CODE_BY_NAME[region_key]

    municipal_headers, municipal_rows = read_sheet(WORKBOOKS["municipal"]["path"])
    provincial_headers, provincial_rows = read_sheet(WORKBOOKS["provincial"]["path"])
    mi = {name: index for index, name in enumerate(municipal_headers)}
    pi = {name: index for index, name in enumerate(provincial_headers)}

    required = {"cd_year", "cd_refnis", "cd_hh_type_nl", "cd_cars_per_hh", "ms_tot_hh", "ms_tot_cars"}
    if not required.issubset(mi) or not required.issubset(pi):
        raise RuntimeError(f"Workbook columns missing: municipal={sorted(required-set(mi))}, provincial={sorted(required-set(pi))}")

    source_codes_by_year: dict[int, set[str]] = defaultdict(set)
    mapped_codes_by_year: dict[int, set[str]] = defaultdict(set)
    source_sets: dict[int, set[str]] = {}
    source_keys: set[tuple[int, str, str, str]] = set()
    household_type_labels: dict[str, str] = {}
    municipal_totals: dict[tuple[int, str, str, str], list[int]] = defaultdict(lambda: [0, 0])

    for row in municipal_rows:
        if not any(value is not None for value in row):
            continue
        year = integer(row[mi["cd_year"]], "municipal year")
        source_code = code5(row[mi["cd_refnis"]])
        household_label = str(row[mi["cd_hh_type_nl"]]).strip()
        household_key = normalise(household_label)
        category = car_category(row[mi["cd_cars_per_hh"]])
        if category not in CAR_CATEGORIES:
            raise RuntimeError(f"Unexpected car-count category: {category!r}")
        if not household_key:
            raise RuntimeError("Empty household type")
        household_type_labels.setdefault(household_key, household_label)
        source_key = (year, source_code, household_key, category)
        if source_key in source_keys:
            raise RuntimeError(f"Duplicate source row: {source_key}")
        source_keys.add(source_key)
        source_codes_by_year[year].add(source_code)

        target_code = MAP_2019_TO_2025.get(source_code, source_code) if year <= 2024 else source_code
        if target_code not in current_codes:
            raise RuntimeError(f"{year}: source municipality {source_code} maps to unknown current code {target_code}")
        mapped_codes_by_year[year].add(target_code)

        households = integer(row[mi["ms_tot_hh"]], f"{year}/{source_code}/{household_label}/{category} households")
        cars = integer(row[mi["ms_tot_cars"]], f"{year}/{source_code}/{household_label}/{category} cars")
        municipal_totals[(year, target_code, household_key, category)][0] += households
        municipal_totals[(year, target_code, household_key, category)][1] += cars

    years = sorted(source_codes_by_year)
    if years != list(range(2017, 2026)):
        raise RuntimeError(f"Unexpected household-car reference years: {years}")
    if len(household_type_labels) != 5:
        raise RuntimeError(f"Expected five household types, found {household_type_labels}")

    source_counts = {}
    mapped_counts = {}
    historical_codes_aggregated = {}
    missing_combinations = {}
    for year in years:
        source_sets[year] = source_codes_by_year[year]
        source_counts[str(year)] = len(source_codes_by_year[year])
        mapped_counts[str(year)] = len(mapped_codes_by_year[year])
        historical_codes_aggregated[str(year)] = len(source_codes_by_year[year]) - len(mapped_codes_by_year[year])
        if mapped_codes_by_year[year] != current_codes:
            missing = sorted(current_codes - mapped_codes_by_year[year])
            extra = sorted(mapped_codes_by_year[year] - current_codes)
            raise RuntimeError(f"{year}: incomplete 565-municipality crosswalk; missing={missing[:10]}, extra={extra[:10]}")
        expected = len(current_codes) * len(household_type_labels) * len(CAR_CATEGORIES)
        actual = sum(1 for key in municipal_totals if key[0] == year)
        missing_combinations[str(year)] = expected - actual

    for year in range(2017, 2025):
        if source_sets[year] != source_sets[2019]:
            raise RuntimeError(f"{year}: source geography differs from the 2019 municipal geography")

    provincial_totals: dict[tuple[int, int, str, str], tuple[int, int]] = {}
    provincial_geos: set[int] = set()
    for row in provincial_rows:
        if not any(value is not None for value in row):
            continue
        year = integer(row[pi["cd_year"]], "provincial year")
        geo = integer(row[pi["cd_refnis"]], "provincial NIS code")
        household_key = normalise(row[pi["cd_hh_type_nl"]])
        category = car_category(row[pi["cd_cars_per_hh"]])
        key = (year, geo, household_key, category)
        if key in provincial_totals:
            raise RuntimeError(f"Duplicate provincial row: {key}")
        provincial_geos.add(geo)
        provincial_totals[key] = (
            integer(row[pi["ms_tot_hh"]], f"{key} households"),
            integer(row[pi["ms_tot_cars"]], f"{key} cars"),
        )

    geo_members: dict[int, set[str]] = {
        1000: set(current_codes),
        2000: {code for code in current_codes if region_by_municipality[code] == 2000},
        3000: {code for code in current_codes if region_by_municipality[code] == 3000},
        4000: {code for code in current_codes if region_by_municipality[code] == 4000},
    }
    for province_code in set(province_by_municipality.values()):
        geo_members[province_code] = {
            code for code in current_codes if province_by_municipality[code] == province_code
        }
    if set(geo_members) != provincial_geos:
        raise RuntimeError(f"Geography mismatch: municipality-derived={sorted(geo_members)}, provincial={sorted(provincial_geos)}")
    if any(not members for members in geo_members.values()):
        raise RuntimeError("At least one province/region has no current municipalities")

    mismatches = []
    comparison_count = 0
    for year in years:
        for geo, members in geo_members.items():
            for household_key in household_type_labels:
                for category in CAR_CATEGORIES:
                    municipal_households = 0
                    municipal_cars = 0
                    for code in members:
                        households, cars = municipal_totals.get((year, code, household_key, category), (0, 0))
                        municipal_households += households
                        municipal_cars += cars
                    expected = provincial_totals.get((year, geo, household_key, category))
                    if expected is None:
                        raise RuntimeError(f"Missing provincial comparison row: {(year, geo, household_key, category)}")
                    comparison_count += 1
                    if (municipal_households, municipal_cars) != expected:
                        mismatches.append({
                            "year": year,
                            "geo": geo,
                            "householdType": household_key,
                            "carsPerHousehold": category,
                            "municipal": [municipal_households, municipal_cars],
                            "provincial": list(expected),
                        })

    if mismatches:
        raise RuntimeError(f"{len(mismatches)} municipal/provincial reconciliation mismatches; first={mismatches[:5]}")

    national_summary = {}
    for year in years:
        total_households = total_cars = households_without_car = 0
        for code in current_codes:
            for household_key in household_type_labels:
                for category in CAR_CATEGORIES:
                    households, cars = municipal_totals.get((year, code, household_key, category), (0, 0))
                    total_households += households
                    total_cars += cars
                    if category == "0":
                        households_without_car += households
        brussels_households = brussels_no_car = 0
        for code in geo_members[4000]:
            for household_key in household_type_labels:
                for category in CAR_CATEGORIES:
                    households, cars = municipal_totals.get((year, code, household_key, category), (0, 0))
                    brussels_households += households
                    if category == "0":
                        brussels_no_car += households
        national_summary[str(year)] = {
            "households": total_households,
            "householdsWithoutCar": households_without_car,
            "householdsWithoutCarPct": round(households_without_car / total_households * 100, 4),
            "householdsWithAtLeastOneCarPct": round((total_households - households_without_car) / total_households * 100, 4),
            "totalCars": total_cars,
            "carsPerHousehold": round(total_cars / total_households, 4),
            "brusselsHouseholdsWithoutCarPct": round(brussels_no_car / brussels_households * 100, 4),
        }

    if round(national_summary["2024"]["householdsWithAtLeastOneCarPct"]) != 72 or round(national_summary["2025"]["householdsWithAtLeastOneCarPct"]) != 72:
        raise RuntimeError("National car-ownership shares do not match Statbel's published rounded 72% benchmark")
    if round(national_summary["2024"]["brusselsHouseholdsWithoutCarPct"], 1) != 56.4:
        raise RuntimeError("2024 Brussels no-car share does not match Statbel's published 56.4% benchmark")
    if round(national_summary["2025"]["brusselsHouseholdsWithoutCarPct"], 1) != 56.9:
        raise RuntimeError("2025 Brussels no-car share does not match Statbel's published 56.9% benchmark")

    return {
        "years": years,
        "municipalities": len(current_codes),
        "householdTypes": [
            {"key": key, "label": household_type_labels[key]}
            for key in household_type_labels
        ],
        "carCategories": CAR_CATEGORIES,
        "sourceMunicipalitiesByYear": source_counts,
        "currentMunicipalityCoverageByYear": mapped_counts,
        "historicalCodesAggregatedByYear": historical_codes_aggregated,
        "missingMunicipalCombinationsByYear": missing_combinations,
        "geographiesReconciled": sorted(geo_members),
        "municipalToProvinceAndNationalComparisons": comparison_count,
        "reconciliationMismatches": mismatches,
        "allGeographicTotalsReconcile": not mismatches,
        "missingCombinationsAreZeroValidatedByProvincialTotals": True,
        "nationalSummaryByYear": national_summary,
        "publishedBenchmarks": {
            "2024": {
                "statbelNationalHouseholdsWithAtLeastOneCarRoundedPct": 72,
                "statbelBrusselsHouseholdsWithoutCarPct": 56.4,
                "computedNationalHouseholdsWithAtLeastOneCarPct": national_summary["2024"]["householdsWithAtLeastOneCarPct"],
                "computedBrusselsHouseholdsWithoutCarPct": national_summary["2024"]["brusselsHouseholdsWithoutCarPct"],
            },
            "2025": {
                "statbelNationalHouseholdsWithAtLeastOneCarRoundedPct": 72,
                "statbelBrusselsHouseholdsWithoutCarPct": 56.9,
                "computedNationalHouseholdsWithAtLeastOneCarPct": national_summary["2025"]["householdsWithAtLeastOneCarPct"],
                "computedBrusselsHouseholdsWithoutCarPct": national_summary["2025"]["brusselsHouseholdsWithoutCarPct"],
            },
        },
    }

def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = {name: download_workbook(name, spec) for name, spec in WORKBOOKS.items()}
    analysis = analyse()
    report = {
        "retrievedAt": datetime.now().astimezone().isoformat(),
        "workbooks": results,
        "analysis": analysis,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "analysis": {
            "years": analysis["years"],
            "municipalities": analysis["municipalities"],
            "sourceMunicipalitiesByYear": analysis["sourceMunicipalitiesByYear"],
            "currentMunicipalityCoverageByYear": analysis["currentMunicipalityCoverageByYear"],
            "missingMunicipalCombinationsByYear": analysis["missingMunicipalCombinationsByYear"],
            "municipalToProvinceAndNationalComparisons": analysis["municipalToProvinceAndNationalComparisons"],
            "allGeographicTotalsReconcile": analysis["allGeographicTotalsReconcile"],
            "nationalSummaryByYear": analysis["nationalSummaryByYear"],
        },
        "workbooks": {
            name: {
                "bytes": result["download"]["contentLength"],
                "sha256": result["download"]["sha256"],
                "sheets": [
                    {"name": sheet["name"], "rows": sheet["maxRow"], "columns": sheet["maxColumn"]}
                    for sheet in result["sheets"]
                ],
            }
            for name, result in results.items()
        },
        "report": str(REPORT_PATH),
    }, ensure_ascii=False))

if __name__ == "__main__":
    main()
