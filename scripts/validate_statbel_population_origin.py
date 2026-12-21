#!/usr/bin/env python3
"""Validate Statbel municipal origin workbook against current NIS and population data."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "statbel-population-origin-probe"
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
POPULATION_PATH = ROOT / "src/data/generated/statbel-population-1992-2026.json"
WORKBOOK_GLOB = "03-Herkomst%20per%20gemeente.xlsx"
YEARS = list(range(2000, 2027))
REGION_CODES = {"02000": "Vlaanderen", "03000": "Wallonië", "04000": "Brussel"}

# Reuse the official Statbel REFNIS harmonisation already applied to the
# municipality population series.
MAP_2018_TO_2019: dict[str, str] = {}
MERGERS_2019 = {
    "45068": ["45017", "45057"],
    "44085": ["44072", "44080", "44036"],
    "72042": ["72040", "71047"],
    "72043": ["72025", "72029"],
    "12041": ["12030", "12034"],
    "44083": ["44011", "44049"],
    "44084": ["44001", "44029"],
}
for new_code, old_codes in MERGERS_2019.items():
    for old_code in old_codes:
        MAP_2018_TO_2019[old_code] = new_code
MAP_2018_TO_2019.update({
    "55022": "58001",
    "56011": "58002",
    "56085": "58003",
    "56087": "58004",
    "52063": "55085",
    "52043": "55086",
    "55010": "51067",
    "55039": "51068",
    "55023": "51069",
    "54007": "57096",
    "54010": "57097",
})

MAP_2019_TO_2025: dict[str, str] = {}
MERGERS_2025 = {
    "11002": ["11002", "11007"],
    "23106": ["23023", "23024", "23032"],
    "37021": ["37012", "37018"],
    "37022": ["37007", "37015"],
    "44086": ["44012", "44048"],
    "44087": ["44034", "44073"],
    "44088": ["44040", "44043"],
    "46029": ["46014", "44045"],
    "46030": ["46003", "46013", "11056"],
    "71071": ["71069", "71057"],
    "71072": ["71022", "73040"],
    "73110": ["73006", "73032"],
    "73111": ["73009", "73083"],
    "82039": ["82003", "82005"],
}
for new_code, old_codes in MERGERS_2025.items():
    for old_code in old_codes:
        MAP_2019_TO_2025[old_code] = new_code


def as_code(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, (int, float)) and float(value).is_integer():
        return str(int(value)).zfill(5)
    code = str(value).strip()
    if code.endswith(".0"):
        code = code[:-2]
    return code.zfill(5) if code.isdigit() else None


def current_code(source_code: str, year: int) -> str:
    if year <= 2018:
        source_code = MAP_2018_TO_2019.get(source_code, source_code)
        source_code = MAP_2019_TO_2025.get(source_code, source_code)
    elif year <= 2024:
        source_code = MAP_2019_TO_2025.get(source_code, source_code)
    return source_code


def to_int(value: Any, label: str) -> int:
    if value is None or value == "":
        return 0
    if isinstance(value, bool):
        raise ValueError(f"Unexpected boolean in {label}")
    if isinstance(value, float) and not value.is_integer():
        raise ValueError(f"Non-integer count in {label}: {value}")
    result = int(value)
    if result < 0:
        raise ValueError(f"Negative count in {label}: {result}")
    return result


def validate_row(values: list[int], label: str) -> None:
    checks = [
        (values[0] + values[1], values[2], "Belgian background"),
        (values[3] + values[4], values[5], "Belgian first nationality / one parent"),
        (values[6] + values[7], values[8], "Belgian first nationality / both parents"),
        (values[9] + values[10], values[11], "Foreign first nationality"),
        (values[12] + values[13], values[14], "Belgian foreign background"),
        (values[15] + values[16], values[17], "Non-Belgian"),
        (values[0] + values[3] + values[6] + values[9] + values[15], values[18], "Born in Belgium"),
        (values[1] + values[4] + values[7] + values[10] + values[16], values[19], "Born outside Belgium"),
        (values[2] + values[14] + values[17], values[20], "Total population by origin"),
        (values[18] + values[19], values[20], "Total population by birthplace"),
        (values[3] + values[6] + values[9], values[12], "Foreign-background born in Belgium"),
        (values[4] + values[7] + values[10], values[13], "Foreign-background born outside Belgium"),
        (values[5] + values[8] + values[11], values[14], "Foreign-background total"),
    ]
    for actual, expected, description in checks:
        if actual != expected:
            raise ValueError(f"{label}: {description} does not reconcile ({actual} != {expected})")


def main() -> None:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_by_id = {str(item["id"]).zfill(5): item for item in municipalities}
    current_ids = set(municipality_by_id)
    if len(current_ids) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(current_ids)}")

    population = json.loads(POPULATION_PATH.read_text(encoding="utf-8"))
    population_years = population["metadata"]["years"]
    population_by_id = {item["id"]: item for item in population["municipalities"]}
    if population_years != list(range(1992, 2027)) or set(population_by_id) != current_ids:
        raise SystemExit("The validated population reference does not match the current 565 municipalities / 1992-2026")

    candidates = list(OUT.glob(WORKBOOK_GLOB))
    if len(candidates) != 1:
        raise SystemExit(f"Expected one basic origin workbook matching {WORKBOOK_GLOB}, found {len(candidates)}")
    workbook = load_workbook(candidates[0], read_only=True, data_only=True)
    results = []
    example_2026 = {}

    for year in YEARS:
        sheet_name = str(year)
        if sheet_name not in workbook.sheetnames:
            raise SystemExit(f"Missing Statbel origin worksheet {sheet_name}")
        sheet = workbook[sheet_name]
        aggregated: dict[str, list[int]] = {}
        source_codes: set[str] = set()
        belgium_total: list[int] | None = None
        published_regions: dict[str, list[int]] = {}

        for row_number, row in enumerate(sheet.iter_rows(min_row=8, values_only=True), start=8):
            code = as_code(row[1] if len(row) > 1 else None)
            if code == "01000":
                belgium_total = [to_int(row[index], f"{year} Belgium column {index + 1}") for index in range(2, 23)]
                continue
            if code in {"02000", "03000", "04000"}:
                published_regions[REGION_CODES[code]] = [
                    to_int(row[index], f"{year} region {code} column {index + 1}")
                    for index in range(2, 23)
                ]
                continue
            if not code or len(code) != 5 or code.endswith("000") or code in {"03001", "20001", "20002"}:
                continue

            source_codes.add(code)
            target = current_code(code, year)
            if target not in current_ids:
                raise ValueError(f"{year} row {row_number}: unexpected NIS {code} -> {target}")
            values = [to_int(row[index], f"{year} NIS {code} column {index + 1}") for index in range(2, 23)]
            validate_row(values, f"{year} NIS {code}")
            if target not in aggregated:
                aggregated[target] = [0] * 21
            aggregated[target] = [left + right for left, right in zip(aggregated[target], values)]

        missing = sorted(current_ids - set(aggregated))
        extra = sorted(set(aggregated) - current_ids)
        if missing or extra or len(aggregated) != 565:
            raise ValueError(f"{year}: expected 565 municipalities; missing={missing[:10]}, extra={extra[:10]}")
        if belgium_total is None or set(published_regions) != set(REGION_CODES.values()):
            raise ValueError(f"{year}: Belgium or one of the three regional published totals is missing")

        municipal_total = [sum(values[index] for values in aggregated.values()) for index in range(21)]
        if municipal_total != belgium_total:
            raise ValueError(f"{year}: municipal totals do not reconcile to the published Belgium row")

        for region_name in REGION_CODES.values():
            region_total = [
                sum(values[index] for code, values in aggregated.items()
                    if municipality_by_id[code]["region"] == region_name)
                for index in range(21)
            ]
            if region_total != published_regions[region_name]:
                raise ValueError(f"{year}: {region_name} municipal values do not reconcile to the published region row")

        population_index = year - 1992
        population_mismatches = []
        for code, values in aggregated.items():
            reference = population_by_id[code]["populationByYear"][population_index]
            if values[20] != reference:
                population_mismatches.append({
                    "id": code,
                    "name": municipality_by_id[code]["name"],
                    "originTotal": values[20],
                    "populationReference": reference,
                })
        if population_mismatches:
            raise ValueError(f"{year}: {len(population_mismatches)} municipality totals differ from the validated population series; first={population_mismatches[:5]}")

        results.append({
            "year": year,
            "sourceMunicipalityCodes": len(source_codes),
            "harmonisedMunicipalities": len(aggregated),
            "belgiumTotal": belgium_total[20],
            "belgianBackground": municipal_total[2],
            "belgianForeignBackground": municipal_total[14],
            "nonBelgian": municipal_total[17],
            "bornOutsideBelgium": municipal_total[19],
            "regionTotals": {name: published_regions[name][20] for name in REGION_CODES.values()},
            "populationReferenceMatches": 565,
        })
        if year == 2026:
            for code in ("11002", "73028"):
                values = aggregated[code]
                example_2026[code] = {
                    "name": municipality_by_id[code]["name"],
                    "belgianBackground": values[2],
                    "belgianForeignBackground": values[14],
                    "nonBelgian": values[17],
                    "bornOutsideBelgium": values[19],
                    "total": values[20],
                }

    workbook.close()
    report = {
        "sourceWorkbook": str(candidates[0]),
        "sourcePage": "https://statbel.fgov.be/nl/themas/bevolking/structuur-van-de-bevolking/herkomst",
        "validatedAt": datetime.now(timezone.utc).isoformat(),
        "referenceYears": YEARS,
        "municipalityCount": 565,
        "crosswalk": "Same official 2019 and 2025 REFNIS crosswalk used by the validated Statbel population series.",
        "validation": {
            "allYearsHave565Municipalities": True,
            "allMunicipalitiesMatchCurrentPopulationCatalogue": True,
            "allMunicipalPopulationTotalsMatchPopulationSeries": True,
            "allMunicipalSumsMatchBelgiumTotals": True,
            "allMunicipalSumsMatchRegionalTotals": True,
            "allOriginAndBirthplaceComponentsReconcile": True,
        },
        "years": results,
        "examples2026": example_2026,
    }
    target = OUT / "validation.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Validated 565 municipalities × {len(YEARS)} years = {565 * len(YEARS):,} municipality-year observations.")
    print("All origin/birthplace components, NIS harmonisation, municipal totals, regional totals and population-reference totals reconcile.")
    print(f"2026 examples: {json.dumps(example_2026, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
