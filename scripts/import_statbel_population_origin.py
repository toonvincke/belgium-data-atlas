#!/usr/bin/env python3
"""Import Statbel's municipal population by origin and country of birth (2000–2026).

Historical municipal codes are harmonised to the current 565 municipalities
using the same official 2019/2025 REFNIS crosswalk as the other population
importers. The importer validates all source and derived aggregates before
writing the generated JSON.
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from openpyxl import load_workbook

from ingest_statbel_nationality_population import (
    GERMAN_SPEAKING_COMMUNITY_CODES,
    PROVINCE_CODES,
    REGION_CODES,
    current_code,
)

ROOT = Path(__file__).resolve().parents[1]
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
POPULATION_PATH = ROOT / "src/data/generated/statbel-population-1992-2026.json"
NATIONALITY_PATH = ROOT / "src/data/generated/statbel-nationality-population-1992-2026.json"
OUTPUT_PATH = ROOT / "src/data/generated/statbel-population-origin-2000-2026.json"
SOURCE_PAGE_URL = "https://statbel.fgov.be/en/themes/population/structure-population/origin"
SOURCE_URL = (
    "https://statbel.fgov.be/sites/default/files/files/documents/bevolking/"
    "5.13%20Herkomst/Origin%20per%20municipality.xlsx"
)
YEARS = list(range(2000, 2027))

VALUE_FIELDS = [
    "belgianBackgroundBornInBelgiumByYear",
    "belgianBackgroundBornAbroadByYear",
    "belgianBackgroundPopulationByYear",
    "belgianForeignBackgroundBornInBelgiumByYear",
    "belgianForeignBackgroundBornAbroadByYear",
    "belgianForeignBackgroundPopulationByYear",
    "nonBelgianBornInBelgiumByYear",
    "nonBelgianBornAbroadByYear",
    "nonBelgianPopulationByYear",
    "bornInBelgiumPopulationByYear",
    "bornAbroadPopulationByYear",
    "totalPopulationByYear",
]


def fetch_workbook() -> bytes:
    request = urllib.request.Request(
        SOURCE_URL,
        headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"},
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        if response.status != 200:
            raise SystemExit(f"Statbel download returned HTTP {response.status}")
        content = response.read()
    if len(content) < 1_000_000:
        raise SystemExit(f"Statbel workbook is unexpectedly small: {len(content)} bytes")
    return content


def as_int(value: Any, context: str) -> int:
    if value is None or isinstance(value, bool):
        raise SystemExit(f"Missing/non-numeric population value at {context}: {value!r}")
    number = int(value)
    if number != value:
        raise SystemExit(f"Non-integer population value at {context}: {value!r}")
    if number < 0:
        raise SystemExit(f"Negative population value at {context}: {number}")
    return number


def aggregate_records(
    municipality_ids: list[str],
    records: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for field in VALUE_FIELDS:
        result[field] = [
            sum(records[code][field][index] for code in municipality_ids)
            for index in range(len(YEARS))
        ]
    return result


def add_shares(record: dict[str, Any]) -> dict[str, Any]:
    totals = record["totalPopulationByYear"]
    for field, share_field in (
        ("belgianBackgroundPopulationByYear", "belgianBackgroundShareByYear"),
        ("belgianForeignBackgroundPopulationByYear", "belgianForeignBackgroundShareByYear"),
        ("nonBelgianPopulationByYear", "nonBelgianShareByYear"),
        ("bornAbroadPopulationByYear", "bornAbroadShareByYear"),
    ):
        record[share_field] = [
            round((value / total) * 100, 6) if total else 0
            for value, total in zip(record[field], totals)
        ]
    return record


def main() -> None:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_by_id = {str(item["id"]).zfill(5): item for item in municipalities}
    current_ids = set(municipality_by_id)
    if len(current_ids) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(current_ids)}")
    if not GERMAN_SPEAKING_COMMUNITY_CODES.issubset(current_ids):
        raise SystemExit("German-speaking Community codes do not match the current municipality catalogue.")

    population_data = json.loads(POPULATION_PATH.read_text(encoding="utf-8"))
    population_years = population_data["metadata"]["years"]
    population_by_id = {
        str(item["id"]).zfill(5): item["populationByYear"]
        for item in population_data["municipalities"]
    }
    if set(population_by_id) != current_ids:
        raise SystemExit("Existing population series does not match the current municipality catalogue.")

    nationality_data = json.loads(NATIONALITY_PATH.read_text(encoding="utf-8"))
    nationality_years = nationality_data["years"]
    nationality_by_id = {
        str(item["id"]).zfill(5): item["nonBelgianPopulationByYear"]
        for item in nationality_data["municipalities"]
    }
    if set(nationality_by_id) != current_ids:
        raise SystemExit("Nationality population series does not match the current municipality catalogue.")

    workbook_bytes = fetch_workbook()
    with NamedTemporaryFile(suffix=".xlsx") as temporary:
        temporary.write(workbook_bytes)
        temporary.flush()
        workbook = load_workbook(temporary.name, read_only=True, data_only=True)

        expected_sheets = {str(year) for year in YEARS}
        if not expected_sheets.issubset(set(workbook.sheetnames)):
            raise SystemExit(f"Missing annual sheets: {sorted(expected_sheets - set(workbook.sheetnames))}")

        raw_counts: dict[str, int] = {}
        values_by_municipality: dict[str, dict[str, list[int]]] = {
            code: {field: [] for field in VALUE_FIELDS}
            for code in current_ids
        }

        for year in YEARS:
            rows = list(workbook[str(year)].iter_rows(values_only=True))
            header_index = next(
                (
                    index for index, row in enumerate(rows)
                    if row and row[0] == "Place of residence" and row[1] == "NIS code"
                ),
                None,
            )
            if header_index is None:
                raise SystemExit(f"{year}: could not find Place of residence / NIS code header.")

            source_municipalities: list[tuple[str, str, list[int]]] = []
            aggregate_rows: dict[int, list[int]] = {}
            for row in rows[header_index + 1:]:
                if not row or not isinstance(row[1], (int, float)):
                    continue
                name = str(row[0]).strip()
                source_code = str(int(row[1])).zfill(5)
                values = [
                    as_int(row[index], f"{year}/{source_code}/column-{index + 1}")
                    for index in range(2, 23)
                ]
                code_number = int(source_code)
                if code_number == 1000 or code_number in (2000, 3000, 4000):
                    aggregate_rows[code_number] = values
                    continue
                if name.lower().startswith(("province of ", "arrondissement of ")):
                    aggregate_rows[code_number] = values
                    continue
                if code_number % 1000 == 0:
                    aggregate_rows[code_number] = values
                    continue
                source_municipalities.append((source_code, name, values))

            expected_raw_count = 589 if year <= 2018 else 581 if year <= 2024 else 565
            source_codes = [item[0] for item in source_municipalities]
            if len(source_codes) != expected_raw_count or len(set(source_codes)) != expected_raw_count:
                raise SystemExit(
                    f"{year}: expected {expected_raw_count} unique raw municipalities; "
                    f"found {len(source_codes)} rows / {len(set(source_codes))} unique codes."
                )
            if 1000 not in aggregate_rows:
                raise SystemExit(f"{year}: missing official Belgium aggregate.")
            raw_counts[str(year)] = len(source_codes)

            belgium_values = aggregate_rows[1000]
            raw_sums = [
                sum(values[index] for _, _, values in source_municipalities)
                for index in range(21)
            ]
            if raw_sums != belgium_values:
                raise SystemExit(f"{year}: raw municipal sums do not reconcile to Belgium.")

            aggregated: dict[str, list[int]] = {}
            for source_code, name, values in source_municipalities:
                target_code = current_code(source_code, year)
                if target_code not in current_ids:
                    raise SystemExit(
                        f"{year}: source NIS {source_code} ({name}) maps to unknown current code {target_code}."
                    )
                if target_code not in aggregated:
                    aggregated[target_code] = [0] * 21
                aggregated[target_code] = [
                    current + value for current, value in zip(aggregated[target_code], values)
                ]

            if set(aggregated) != current_ids or len(aggregated) != 565:
                missing = sorted(current_ids - set(aggregated))
                extra = sorted(set(aggregated) - current_ids)
                raise SystemExit(
                    f"{year}: harmonisation coverage failure; missing={missing[:20]}, extra={extra[:20]}"
                )

            population_index = population_years.index(year)
            nationality_index = nationality_years.index(year)
            for code, values in aggregated.items():
                for start in (0, 3, 6, 9, 12, 15, 18):
                    if values[start] + values[start + 1] != values[start + 2]:
                        raise SystemExit(f"{year}/{code}: birthplace split does not reconcile for group {start}.")
                if [
                    sum(values[start + offset] for start in (3, 6, 9))
                    for offset in range(3)
                ] != values[12:15]:
                    raise SystemExit(f"{year}/{code}: Belgian foreign-background subgroups do not reconcile.")
                if [
                    values[offset] + values[12 + offset] + values[15 + offset]
                    for offset in range(3)
                ] != values[18:21]:
                    raise SystemExit(f"{year}/{code}: origin groups do not reconcile to total population.")
                if values[20] != population_by_id[code][population_index]:
                    raise SystemExit(
                        f"{year}/{code}: total population {values[20]} does not match "
                        f"existing population series {population_by_id[code][population_index]}."
                    )
                if values[17] != nationality_by_id[code][nationality_index]:
                    raise SystemExit(
                        f"{year}/{code}: non-Belgian count {values[17]} does not match "
                        f"nationality stock {nationality_by_id[code][nationality_index]}."
                    )

                target = values_by_municipality[code]
                for field, value in zip(VALUE_FIELDS, (
                    values[0], values[1], values[2],
                    values[12], values[13], values[14],
                    values[15], values[16], values[17],
                    values[18], values[19], values[20],
                )):
                    target[field].append(value)

            # Regional aggregates retain the same boundaries throughout this series.
            for region, aggregate_code in REGION_CODES.items():
                source_aggregate = aggregate_rows.get(int(aggregate_code))
                members = [code for code, item in municipality_by_id.items() if item["region"] == region]
                if source_aggregate is None or not members:
                    raise SystemExit(f"{year}: missing region aggregate or membership for {region}.")
                calculated = [
                    sum(aggregated[code][index] for code in members)
                    for index in range(21)
                ]
                if calculated != source_aggregate:
                    raise SystemExit(f"{year}: {region} aggregate does not reconcile.")

            # Province boundaries changed with 2025 mergers, including a cross-province merger.
            # Only compare to the source once the source and current boundaries align.
            if year >= 2025:
                for province, aggregate_code in PROVINCE_CODES.items():
                    source_aggregate = aggregate_rows.get(int(aggregate_code))
                    members = [code for code, item in municipality_by_id.items() if item["province"] == province]
                    if source_aggregate is None or not members:
                        raise SystemExit(f"{year}: missing province aggregate or membership for {province}.")
                    calculated = [
                        sum(aggregated[code][index] for code in members)
                        for index in range(21)
                    ]
                    if calculated != source_aggregate:
                        raise SystemExit(f"{year}: {province} aggregate does not reconcile.")

        workbook.close()

    municipality_records: list[dict[str, Any]] = []
    for code, values in sorted(values_by_municipality.items()):
        municipality_records.append(add_shares({
            "id": code,
            "name": municipality_by_id[code]["name"],
            "province": municipality_by_id[code]["province"],
            "region": municipality_by_id[code]["region"],
            **values,
        }))

    by_id = {record["id"]: record for record in municipality_records}
    regions = []
    for region in REGION_CODES:
        member_ids = [code for code, item in municipality_by_id.items() if item["region"] == region]
        regions.append(add_shares({"region": region, **aggregate_records(member_ids, by_id)}))

    provinces = []
    for province in PROVINCE_CODES:
        member_ids = [code for code, item in municipality_by_id.items() if item["province"] == province]
        provinces.append(add_shares({"province": province, **aggregate_records(member_ids, by_id)}))

    community = add_shares({
        "name": "Duitstalige Gemeenschap",
        **aggregate_records(sorted(GERMAN_SPEAKING_COMMUNITY_CODES), by_id),
    })
    belgium = add_shares({
        "name": "België",
        **aggregate_records(sorted(current_ids), by_id),
    })

    if belgium["belgianBackgroundPopulationByYear"][-1] != 7522691:
        raise SystemExit("2026 Belgian-background total does not match Statbel's published figure.")
    if belgium["belgianForeignBackgroundPopulationByYear"][-1] != 2709811:
        raise SystemExit("2026 Belgian foreign-background total does not match Statbel's published figure.")
    if belgium["nonBelgianPopulationByYear"][-1] != 1635132:
        raise SystemExit("2026 non-Belgian total does not match Statbel's published figure.")
    if belgium["bornAbroadPopulationByYear"][-1] != 2397671:
        raise SystemExit("2026 foreign-born total does not match Statbel's published figure.")
    if belgium["totalPopulationByYear"][-1] != 11867634:
        raise SystemExit("2026 total population does not match Statbel's published figure.")
    if community["totalPopulationByYear"][-1] != 79515:
        raise SystemExit("2026 German-speaking Community total does not match Statbel's published figure.")

    output = {
        "metadata": {
            "source": "statbel",
            "sourcePageUrl": SOURCE_PAGE_URL,
            "sourceUrl": SOURCE_URL,
            "referencePeriod": "2000–2026",
            "referenceDate": "1 January",
            "frequency": "annual",
            "years": YEARS,
            "municipalityCount": 565,
            "rawMunicipalityCountsByYear": raw_counts,
            "definition": (
                "Statbel origin groups use current and first registered nationality and the first "
                "registered nationality of both parents. Country of birth is a separate variable."
            ),
            "missingParentRule": (
                "Where information about one or both parents is incomplete, Statbel classifies a person "
                "as Belgian with a Belgian background until evidence of a foreign background is found "
                "in the person or a known parent."
            ),
            "interpretationNote": (
                "Origin is not a direct measure of migration, ethnicity or identity. People with Belgian "
                "foreign background may have Belgian nationality and may have been born in Belgium. "
                "Country of birth is a separate measure."
            ),
            "municipalBoundaryNote": (
                "Historical municipality values are harmonised to the current 565 municipalities using "
                "the official 2019 and 2025 REFNIS crosswalks. The source contains 589 municipalities "
                "through 2018, 581 from 2019–2024 and 565 from 2025."
            ),
            "provinceBoundaryNote": (
                "Province aggregates are recomputed from harmonised current municipalities. Because "
                "some 2025 mergers cross former provincial boundaries, historical recomputed province "
                "totals are not expected to match the old-boundary source province totals."
            ),
            "communityNote": (
                "The German-speaking Community aggregate is calculated as the sum of its nine current "
                "municipalities; Statbel's workbook does not publish a separate community row."
            ),
            "validation": (
                "All 21 source columns reconcile from raw municipalities to Belgium for every year; "
                "all municipality/year totals match the validated population series; non-Belgian counts "
                "match the separately validated nationality-stock series; regional totals reconcile for "
                "all years and province totals reconcile for 2025–2026."
            ),
        },
        "years": YEARS,
        "municipalities": municipality_records,
        "regions": regions,
        "provinces": provinces,
        "community": community,
        "belgium": belgium,
    }
    OUTPUT_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Generated {OUTPUT_PATH.relative_to(ROOT)}: "
        f"{len(municipality_records)} municipalities, {len(YEARS)} years; "
        "all source, boundary, population and nationality checks passed."
    )


if __name__ == "__main__":
    main()
