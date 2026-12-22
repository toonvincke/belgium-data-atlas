#!/usr/bin/env python3
"""Validate Statbel municipal vehicle-fleet counts and national reconciliation."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import xlrd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/statbel-vehicle-fleet-probe.json"
TMP = Path("/tmp/statbel-vehicle-fleet-probe")
BASE_URL = (
    "https://statbel.fgov.be/sites/default/files/files/documents/"
    "mobiliteit/1.1%20Verkeer/1.1.2%20Voertuigenparkallen%20en%20-slachtoffers/"
)
PAGE_URL = "https://statbel.fgov.be/nl/themas/mobiliteit/verkeer/voertuigenpark"
NIS_PATTERN = re.compile(r"^\d{5}$")
CATEGORY_KEYS = {
    "personenwagen": "passengerCars",
    "busautocar": "busesAndCoaches",
    "voertuiggoederenvervoer": "goodsVehicles",
    "trekker": "tractors",
    "landbouwtrekker": "agriculturalTractors",
    "speciaalvoertuig": "specialVehicles",
    "moto": "motorcycles",
    "aanhangwagen": "trailers",
    "andereofmissing": "otherOrMissing",
}
FLEET_KEYS = (
    "passengerCars", "busesAndCoaches", "goodsVehicles", "tractors",
    "agriculturalTractors", "specialVehicles", "motorcycles",
)

# Official REFNIS crosswalk used by the validated Statbel population importer.
MERGERS_2019 = {
    "45068": ["45017", "45057"],
    "44085": ["44072", "44080", "44036"],
    "72042": ["72040", "71047"],
    "72043": ["72025", "72029"],
    "12041": ["12030", "12034"],
    "44083": ["44011", "44049"],
    "44084": ["44001", "44029"],
}
MAP_2018_TO_2019: dict[str, str] = {}
for new_code, old_codes in MERGERS_2019.items():
    for old_code in old_codes:
        MAP_2018_TO_2019[old_code] = new_code
MAP_2018_TO_2019.update({
    "55022": "58001", "56011": "58002", "56085": "58003",
    "56087": "58004", "52063": "55085", "52043": "55086",
    "55010": "51067", "55039": "51068", "55023": "51069",
    "54007": "57096", "54010": "57097",
})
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
MAP_2019_TO_2025: dict[str, str] = {}
for new_code, old_codes in MERGERS_2025.items():
    for old_code in old_codes:
        MAP_2019_TO_2025[old_code] = new_code

def normalise(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())

def as_nis(value: Any) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    if not text.isdigit() or len(text) != 5:
        return None
    return text if NIS_PATTERN.fullmatch(text) else None

def as_number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if text in {"", ".", "..", "-", ":", "N/A", "n/a"}:
        return None
    text = text.replace(" ", "")
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".") if text.rfind(",") > text.rfind(".") else text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None

def current_code(source_code: str, year: int) -> str:
    code = source_code
    if year <= 2018:
        code = MAP_2018_TO_2019.get(code, code)
        code = MAP_2019_TO_2025.get(code, code)
    elif year <= 2024:
        code = MAP_2019_TO_2025.get(code, code)
    return code

def download(year: int) -> tuple[Path, dict[str, Any]]:
    TMP.mkdir(parents=True, exist_ok=True)
    filename = f"veh_parc_{year}_nl.xls"
    url = BASE_URL + filename
    path = TMP / filename
    request = urllib.request.Request(url, headers={
        "User-Agent": "Belgium-Data-Atlas-Statbel-Vehicle-Fleet-Probe/2.0",
        "Accept": "*/*",
    })
    with urllib.request.urlopen(request, timeout=180) as response, path.open("wb") as output:
        payload = response.read()
        output.write(payload)
        metadata = {
            "url": url,
            "httpStatus": getattr(response, "status", 200),
            "contentType": response.headers.get("Content-Type"),
            "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    if path.stat().st_size < 1000:
        raise RuntimeError(f"Unexpectedly small Statbel workbook: {filename}")
    return path, metadata

def open_geo(path: Path) -> tuple[Any, Any]:
    workbook = xlrd.open_workbook(str(path), on_demand=True)
    sheet = next(sheet for sheet in workbook.sheets() if sheet.name.startswith("GEO"))
    return workbook, sheet

def date_blocks(sheet: Any) -> list[tuple[int, int]]:
    blocks = []
    for col in range(sheet.ncols):
        value = str(sheet.cell_value(0, col) or "").strip()
        match = re.fullmatch(r"01/08/(20\d{2})", value)
        if match:
            blocks.append((int(match.group(1)), col))
    return blocks

def parse_year_block(
    sheet: Any,
    year: int,
    nis_col: int,
    date_col: int,
    data_start: int,
    current_codes: set[str],
    municipality_meta: dict[str, dict[str, str]],
) -> dict[str, Any]:
    next_dates = [col for block_year, col in date_blocks(sheet) if col > date_col]
    block_end = min(next_dates) - 1 if next_dates else sheet.ncols - 1

    category_columns: dict[str, int] = {}
    total_col = None
    for col in range(data_start, block_end + 1):
        label = normalise(sheet.cell_value(1, col))
        if label in CATEGORY_KEYS:
            category_columns[CATEGORY_KEYS[label]] = col
        elif label == "totaal":
            total_col = col
    required = set(CATEGORY_KEYS.values())
    if set(category_columns) != required:
        raise RuntimeError(
            f"{year}: expected all 9 vehicle categories, found {sorted(category_columns)}"
        )
    if total_col is None:
        total_col = max(category_columns.values()) + 1

    official_categories = {
        key: as_number(sheet.cell_value(2, col))
        for key, col in category_columns.items()
    }
    official_all_categories = as_number(sheet.cell_value(2, total_col))
    if official_all_categories is None:
        official_all_categories = sum(
            value for value in official_categories.values() if value is not None
        )
    official_fleet_total = sum(
        official_categories[key] for key in FLEET_KEYS
        if official_categories[key] is not None
    )

    source_rows: dict[str, dict[str, float | None]] = {}
    unmapped_rows: list[dict[str, Any]] = []
    for row_index in range(3, sheet.nrows):
        source_code = as_nis(sheet.cell_value(row_index, nis_col))
        row_values = {
            key: as_number(sheet.cell_value(row_index, col))
            for key, col in category_columns.items()
        }
        if not source_code or source_code == "99999":
            if any(value is not None for value in row_values.values()):
                unmapped_rows.append({
                    "rowNumber": row_index + 1,
                    "locationFields": [
                        str(sheet.cell_value(row_index, col)).strip()
                        for col in range(max(0, nis_col - 2), nis_col + 2)
                    ],
                    "values": row_values,
                })
            continue
        if source_code in source_rows:
            raise RuntimeError(f"{year}: duplicate source NIS code {source_code}")
        source_rows[source_code] = row_values

    grouped: dict[str, list[dict[str, float | None]]] = {}
    for source_code, values in source_rows.items():
        target = current_code(source_code, year)
        if target not in current_codes:
            raise RuntimeError(f"{year}: unexpected NIS {source_code} maps to {target}")
        grouped.setdefault(target, []).append(values)

    missing_targets = sorted(current_codes - set(grouped))
    if missing_targets or len(grouped) != 565:
        raise RuntimeError(
            f"{year}: REFNIS crosswalk does not cover 565 municipalities; "
            f"missing={missing_targets[:20]}"
        )

    municipal_data: dict[str, dict[str, Any]] = {}
    for code, parts in grouped.items():
        values: dict[str, float | None] = {}
        for key in CATEGORY_KEYS.values():
            parts_for_key = [part[key] for part in parts]
            values[key] = (
                sum(parts_for_key)
                if all(value is not None for value in parts_for_key)
                else None
            )
        fleet_parts = [values[key] for key in FLEET_KEYS]
        values["vehicleFleetTotal"] = (
            sum(fleet_parts) if all(value is not None for value in fleet_parts) else None
        )
        values["allCategoriesTotal"] = (
            sum(values[key] for key in CATEGORY_KEYS.values())
            if all(values[key] is not None for key in CATEGORY_KEYS.values())
            else None
        )
        meta = municipality_meta[code]
        municipal_data[code] = {
            "name": meta["name"],
            "province": meta["province"],
            "region": meta["region"],
            **values,
        }

    unknown_rows = [
        row for row in unmapped_rows
        if "onbekend" in normalise(" ".join(row["locationFields"]))
    ]
    unknown_sums = {
        key: sum(row["values"][key] for row in unknown_rows if row["values"][key] is not None)
        for key in CATEGORY_KEYS.values()
    }
    coverage = {}
    comparisons = {}
    for key in [*CATEGORY_KEYS.values(), "vehicleFleetTotal", "allCategoriesTotal"]:
        values = [municipal_data[code][key] for code in current_codes]
        known_sum = sum(value for value in values if value is not None)
        missing_count = sum(value is None for value in values)
        if key in CATEGORY_KEYS.values():
            official_value = official_categories[key]
        elif key == "vehicleFleetTotal":
            official_value = official_fleet_total
        else:
            official_value = official_all_categories
        coverage[key] = {
            "numericMunicipalities": 565 - missing_count,
            "missingMunicipalities": missing_count,
        }
        unknown_value = unknown_sums.get(key, 0.0)
        reconciled_sum = known_sum + unknown_value
        comparisons[key] = {
            "status": (
                "incomplete" if missing_count
                else "match" if official_value is not None and abs(reconciled_sum - official_value) < 0.000001
                else "mismatch"
            ),
            "municipalSum": known_sum,
            "unknownMunicipalityValue": unknown_value,
            "municipalPlusUnknownSum": reconciled_sum,
            "officialNationalTotal": official_value,
            "difference": None if official_value is None else reconciled_sum - official_value,
            "missingMunicipalities": missing_count,
        }

    return {
        "year": year,
        "sourceMunicipalityRows": len(source_rows),
        "currentMunicipalityCoverage": len(municipal_data),
        "historicalCodesAggregated": len(source_rows) - len(municipal_data),
        "categoryColumns": category_columns,
        "officialNationalTotals": official_categories,
        "officialAllCategoriesTotal": official_all_categories,
        "officialVehicleFleetTotal": official_fleet_total,
        "coverage": coverage,
        "nationalComparisons": comparisons,
        "unmappedRows": unmapped_rows,
        "unknownRows": unknown_rows,
        "unknownMunicipalitySums": unknown_sums,
        "municipalData": municipal_data,
    }

def main() -> None:
    municipalities = json.loads(
        (ROOT / "src/data/generated/municipalities.json").read_text(encoding="utf-8")
    )
    municipality_meta = {
        str(item["id"]).zfill(5): {
            "name": item["name"],
            "province": str(item.get("province") or ""),
            "region": str(item.get("region") or ""),
        }
        for item in municipalities
    }
    current_codes = set(municipality_meta)
    if len(current_codes) != 565:
        raise RuntimeError(f"Expected 565 current municipality codes, found {len(current_codes)}")

    paths: dict[int, Path] = {}
    metadata: dict[int, dict[str, Any]] = {}
    for workbook_year in (2018, 2019, 2026):
        paths[workbook_year], metadata[workbook_year] = download(workbook_year)

    results = []
    wb2018, geo2018 = open_geo(paths[2018])
    for year, date_col in ((2018, 5), (2017, 17), (2016, 29)):
        results.append(parse_year_block(
            geo2018, year, nis_col=2, date_col=date_col, data_start=date_col + 2,
            current_codes=current_codes, municipality_meta=municipality_meta,
        ))
    wb2018.release_resources()

    wb2019, geo2019 = open_geo(paths[2019])
    results.append(parse_year_block(
        geo2019, 2019, nis_col=2, date_col=3, data_start=4,
        current_codes=current_codes, municipality_meta=municipality_meta,
    ))
    wb2019.release_resources()

    wb2026, geo2026 = open_geo(paths[2026])
    for year, date_col in (
        (2020, 18), (2021, 33), (2022, 48), (2023, 64),
        (2024, 80), (2025, 96), (2026, 112),
    ):
        results.append(parse_year_block(
            geo2026, year, nis_col=date_col - 1, date_col=date_col, data_start=date_col + 1,
            current_codes=current_codes, municipality_meta=municipality_meta,
        ))
    wb2026.release_resources()
    results.sort(key=lambda item: item["year"])

    summary = {
        "workbooksDownloaded": [metadata[y] for y in (2018, 2019, 2026)],
        "yearsValidated": [item["year"] for item in results],
        "allYearsMapTo565CurrentMunicipalities": all(
            item["currentMunicipalityCoverage"] == 565 for item in results
        ),
        "yearsWithFullPassengerCarCoverage": [
            item["year"] for item in results
            if item["coverage"]["passengerCars"]["numericMunicipalities"] == 565
        ],
        "yearsWithMatchingPassengerCarNationalTotal": [
            item["year"] for item in results
            if item["nationalComparisons"]["passengerCars"]["status"] == "match"
        ],
        "yearsWithMatchingVehicleFleetNationalTotal": [
            item["year"] for item in results
            if item["nationalComparisons"]["vehicleFleetTotal"]["status"] == "match"
        ],
        "allYearsPassengerCarsFullyCovered": all(
            item["coverage"]["passengerCars"]["numericMunicipalities"] == 565
            for item in results
        ),
        "allYearsPassengerCarsNationallyReconciled": all(
            item["nationalComparisons"]["passengerCars"]["status"] == "match"
            for item in results
        ),
        "allYearsVehicleFleetFullyCovered": all(
            item["coverage"]["vehicleFleetTotal"]["numericMunicipalities"] == 565
            for item in results
        ),
        "unmappedRowsByYear": {
            str(item["year"]): {
                "count": len(item["unmappedRows"]),
                "unknownRows": item["unknownRows"],
                "unknownMunicipalitySums": item["unknownMunicipalitySums"],
                "otherUnmappedRows": [
                    row for row in item["unmappedRows"]
                    if row not in item["unknownRows"]
                ][:5],
            }
            for item in results
        },
        "nationalMismatches": [
            {"year": item["year"], "category": key, **comparison}
            for item in results
            for key, comparison in item["nationalComparisons"].items()
            if comparison["status"] == "mismatch"
        ],
        "leasingRegistrationCaveat": (
            "Vehicles registered to leasing companies are assigned to the municipality "
            "of the company's (head) office; municipal interpretation requires caution."
        ),
        "fuelTypeGeography": "The FUEL worksheet is national, not municipal; municipal GEO data are by vehicle category.",
    }
    report = {
        "probe": "Statbel motor vehicle fleet, municipal REFNIS harmonisation and national reconciliation",
        "sourcePageUrl": PAGE_URL,
        "retrievedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "currentMunicipalityCount": 565,
        "summary": summary,
        "annualResults": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Probe report written to {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
