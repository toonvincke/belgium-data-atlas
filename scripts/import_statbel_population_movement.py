#!/usr/bin/env python3
"""Import and validate Statbel municipal population movement (1992–2025)."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from time import sleep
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
OUTPUT_PATH = ROOT / "src/data/generated/statbel-population-movement-1992-2025.json"
WORKBOOK_CACHE = ROOT / "artifacts/statbel-population-movement/population-movement-92-2025.xlsx"
SOURCE_PAGE_URL = "https://statbel.fgov.be/en/themes/population/population-movement"
SOURCE_URL = (
    "https://statbel.fgov.be/sites/default/files/files/documents/bevolking/"
    "5.2%20Loop%20van%20de%20bevolking/pop1992-mov_en.xlsx"
)
YEARS = list(range(1992, 2026))
SOURCE_FIELDS = [
    "populationStart", "births", "deaths", "naturalBalance",
    "internalIn", "internalOut", "internalBalance",
    "classicInternationalImmigration", "registerChangeIn", "reRegistration",
    "classicInternationalEmigration", "registerChangeOut", "automaticDeletion",
    "internationalBalance", "totalChangeIn", "totalChangeOut",
    "totalChangeBalance", "statisticalAdjustment",
    "belgianToNonBelgian", "nonBelgianToBelgian",
    "populationEnd", "growth",
]
OUTPUT_FIELDS = [
    "populationStartByYear", "populationEndByYear", "birthsByYear", "deathsByYear",
    "naturalBalanceByYear", "internalMigrationInByYear", "internalMigrationOutByYear",
    "internalMigrationBalanceByYear", "internationalImmigrationByYear",
    "internationalEmigrationByYear", "internationalMigrationBalanceByYear",
    "totalPopulationChangeBalanceByYear", "statisticalAdjustmentByYear",
    "belgianToNonBelgianByYear", "nonBelgianToBelgianByYear",
]
AGGREGATE_FIELDS = [
    "internalMigrationInByYear", "internalMigrationOutByYear",
    "internalMigrationBalanceByYear", "internationalImmigrationByYear",
    "internationalEmigrationByYear", "internationalMigrationBalanceByYear",
]


def fetch_workbook() -> bytes:
    if WORKBOOK_CACHE.exists():
        return WORKBOOK_CACHE.read_bytes()
    request = urllib.request.Request(
        SOURCE_URL,
        headers={"User-Agent": "Belgium-Data-Atlas-data-import/1.0"},
    )
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                if response.status != 200:
                    raise RuntimeError(f"Statbel returned HTTP {response.status}")
                payload = response.read()
            if len(payload) < 1_000_000 or not payload.startswith(b"PK"):
                raise RuntimeError(f"Unexpected Statbel workbook payload ({len(payload)} bytes)")
            WORKBOOK_CACHE.parent.mkdir(parents=True, exist_ok=True)
            WORKBOOK_CACHE.write_bytes(payload)
            return payload
        except (urllib.error.URLError, TimeoutError, RuntimeError) as error:
            last_error = error
            if attempt < 2:
                sleep(5 * (attempt + 1))
    raise SystemExit(f"Could not download official Statbel workbook: {last_error}")


def as_int(value: Any, context: str) -> int:
    if value == "-":
        return 0
    if value is None or isinstance(value, bool):
        raise SystemExit(f"Missing count at {context}: {value!r}")
    number = int(value)
    negative_fields = (
        "naturalBalance", "internalBalance", "internationalBalance",
        "totalChangeBalance", "statisticalAdjustment", "growth",
    )
    if number != value or (number < 0 and not context.endswith(negative_fields)):
        raise SystemExit(f"Invalid count at {context}: {value!r}")
    return number


def to_output(values: list[int]) -> dict[str, int]:
    raw = dict(zip(SOURCE_FIELDS, values))
    return {
        "populationStartByYear": raw["populationStart"],
        "populationEndByYear": raw["populationEnd"],
        "birthsByYear": raw["births"],
        "deathsByYear": raw["deaths"],
        "naturalBalanceByYear": raw["naturalBalance"],
        "internalMigrationInByYear": raw["internalIn"],
        "internalMigrationOutByYear": raw["internalOut"],
        "internalMigrationBalanceByYear": raw["internalBalance"],
        "internationalImmigrationByYear": (
            raw["classicInternationalImmigration"] + raw["registerChangeIn"] + raw["reRegistration"]
        ),
        "internationalEmigrationByYear": (
            raw["classicInternationalEmigration"] + raw["registerChangeOut"] + raw["automaticDeletion"]
        ),
        "internationalMigrationBalanceByYear": raw["internationalBalance"],
        "totalPopulationChangeBalanceByYear": raw["totalChangeBalance"],
        "statisticalAdjustmentByYear": raw["statisticalAdjustment"],
        "belgianToNonBelgianByYear": raw["belgianToNonBelgian"],
        "nonBelgianToBelgianByYear": raw["nonBelgianToBelgian"],
    }


def append_output(target: dict[str, list[int]], values: list[int]) -> None:
    for field, value in to_output(values).items():
        target[field].append(value)


def reconcile_geography(
    year: int,
    label: str,
    members: list[str],
    aggregated: dict[str, list[int]],
    source_aggregate: list[int] | None,
    validation_notes: list[str],
) -> None:
    if source_aggregate is None or not members:
        raise SystemExit(f"{year}: missing aggregate or municipality membership for {label}.")
    calculated = [sum(aggregated[code][i] for code in members) for i in range(len(SOURCE_FIELDS))]
    # Internal inflow/outflow and total-change-in/out at an aggregate geography
    # exclude movements that stay inside that geography. Net balances remain additive.
    excluded = {4, 5, 14, 15}
    mismatches = [
        (SOURCE_FIELDS[i], calculated[i], source_aggregate[i])
        for i in range(len(SOURCE_FIELDS))
        if i not in excluded
        and calculated[i] != source_aggregate[i]
        and not (i in {6, 16, 17} and year == 2025 and abs(calculated[i] - source_aggregate[i]) <= 2)
    ]
    if mismatches:
        raise SystemExit(f"{year}: {label} aggregate does not reconcile: {mismatches[:8]}")

    internal_in_difference = calculated[4] - source_aggregate[4]
    internal_out_difference = calculated[5] - source_aggregate[5]
    if internal_in_difference != internal_out_difference:
        difference = internal_in_difference - internal_out_difference
        if year == 2025 and abs(difference) <= 2:
            validation_notes.append(
                f"2025 {label} internal flow aggregation differs by {difference} movements; source values retained."
            )
        else:
            raise SystemExit(f"{year}: {label} internal movements do not cancel within the aggregate.")
    if calculated[14] - source_aggregate[14] != internal_in_difference:
        if not (year == 2025 and abs(calculated[14] - source_aggregate[14] - internal_in_difference) <= 2):
            raise SystemExit(f"{year}: {label} total inflow difference is inconsistent with internal migration.")
    if calculated[15] - source_aggregate[15] != internal_out_difference:
        if not (year == 2025 and abs(calculated[15] - source_aggregate[15] - internal_out_difference) <= 2):
            raise SystemExit(f"{year}: {label} total outflow difference is inconsistent with internal migration.")


def make_geography_record(label_key: str, label: str, raw_years: list[list[int]]) -> dict[str, Any]:
    record: dict[str, Any] = {label_key: label}
    for output_field in OUTPUT_FIELDS:
        record[output_field] = []
    for values in raw_years:
        append_output(record, values)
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

    workbook_bytes = fetch_workbook()
    with WORKBOOK_CACHE.open("wb") as file:
        file.write(workbook_bytes)
    workbook = load_workbook(WORKBOOK_CACHE, read_only=True, data_only=True)
    expected_sheets = {str(year) for year in YEARS}
    if not expected_sheets.issubset(set(workbook.sheetnames)):
        raise SystemExit(f"Missing annual sheets: {sorted(expected_sheets - set(workbook.sheetnames))}")

    raw_counts: dict[str, int] = {}
    validation_notes: list[str] = []
    municipal_raw: dict[str, dict[str, list[int]]] = {
        code: {field: [] for field in SOURCE_FIELDS}
        for code in current_ids
    }
    region_raw = {region: [] for region in REGION_CODES}
    province_raw = {province: [] for province in PROVINCE_CODES}
    belgium_raw: list[list[int]] = []

    for year in YEARS:
        rows = list(workbook[str(year)].iter_rows(values_only=True))
        header_index = next(
            (i for i, row in enumerate(rows) if row and row[0] == "NIS CODE" and row[1] == "PLACE OF RESIDENCE"),
            None,
        )
        if header_index is None:
            raise SystemExit(f"{year}: missing NIS CODE / PLACE OF RESIDENCE header.")

        source_municipalities: list[tuple[str, str, list[int]]] = []
        aggregate_rows: dict[int, list[int]] = {}
        for row in rows[header_index + 3:]:
            if not row or not row[0] or not str(row[0]).strip().isdigit():
                continue
            source_code = str(row[0]).zfill(5)
            name = str(row[1]).strip()
            raw_values = list(row[2:25])
            if len(raw_values) < 23:
                raise SystemExit(f"{year}/{source_code}: incomplete row.")
            values = [
                as_int(value, f"{year}/{source_code}/{SOURCE_FIELDS[i]}")
                for i, value in enumerate(raw_values[:22])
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

        expected_raw_count = 589 if year <= 2017 else 581 if year <= 2023 else 565
        source_codes = [item[0] for item in source_municipalities]
        if len(source_codes) != expected_raw_count or len(set(source_codes)) != expected_raw_count:
            raise SystemExit(
                f"{year}: expected {expected_raw_count} unique source municipalities; "
                f"found {len(source_codes)} rows / {len(set(source_codes))} unique codes."
            )
        if 1000 not in aggregate_rows:
            raise SystemExit(f"{year}: missing Belgium aggregate.")
        raw_counts[str(year)] = len(source_codes)
        belgium_values = aggregate_rows[1000]
        raw_sums = [
            sum(values[i] for _, _, values in source_municipalities)
            for i in range(len(SOURCE_FIELDS))
        ]

        # Internal movements cancel nationally. Municipal sums include all local
        # moves, while the Belgium row reports zero internal inflow/outflow.
        internal_net_difference = raw_sums[4] - raw_sums[5]
        if belgium_values[4] != 0 or belgium_values[5] != 0 or abs(internal_net_difference) > (2 if year == 2025 else 0):
            raise SystemExit(f"{year}: internal migration inflows/outflows do not reconcile at Belgium level.")
        if year == 2025 and internal_net_difference != 0:
            validation_notes.append(
                "2025 municipal sums differ from the Belgium source row by two for internal balance, "
                "total population-change balance and statistical adjustment. The +2/-2 differences cancel "
                "in the final population total; source values are retained without adjustment."
            )
        if raw_sums[14] != belgium_values[14] + raw_sums[4]:
            raise SystemExit(f"{year}: municipal total-change inflow does not reconcile to Belgium plus internal moves.")
        if raw_sums[15] != belgium_values[15] + raw_sums[5]:
            raise SystemExit(f"{year}: municipal total-change outflow does not reconcile to Belgium plus internal moves.")
        excluded = {4, 5, 14, 15}
        mismatches = [
            (SOURCE_FIELDS[i], raw_sums[i], belgium_values[i])
            for i in range(len(SOURCE_FIELDS))
            if i not in excluded
            and raw_sums[i] != belgium_values[i]
            and not (i in {6, 16, 17} and year == 2025 and abs(raw_sums[i] - belgium_values[i]) <= 2)
        ]
        if mismatches:
            raise SystemExit(f"{year}: raw municipal totals do not reconcile to Belgium: {mismatches[:10]}")

        aggregated: dict[str, list[int]] = {}
        for source_code, name, values in source_municipalities:
            target_code = source_code if year >= 2024 else current_code(
                source_code, max(year, 2019) if year >= 2018 else year
            )
            if target_code not in current_ids:
                raise SystemExit(f"{year}: {source_code} ({name}) maps to unknown current code {target_code}.")
            if target_code not in aggregated:
                aggregated[target_code] = [0] * len(SOURCE_FIELDS)
            aggregated[target_code] = [
                a + b for a, b in zip(aggregated[target_code], values)
            ]

        if set(aggregated) != current_ids or len(aggregated) != 565:
            raise SystemExit(
                f"{year}: harmonisation coverage failure; missing={sorted(current_ids - set(aggregated))[:20]}"
            )

        population_index = population_years.index(year)
        next_population_index = population_years.index(year + 1)
        for code, values in aggregated.items():
            raw = dict(zip(SOURCE_FIELDS, values))
            international_in_total = (
                raw["classicInternationalImmigration"] + raw["registerChangeIn"] + raw["reRegistration"]
            )
            international_out_total = (
                raw["classicInternationalEmigration"] + raw["registerChangeOut"] + raw["automaticDeletion"]
            )
            checks = {
                "natural balance": raw["naturalBalance"] == raw["births"] - raw["deaths"],
                "internal balance": raw["internalBalance"] == raw["internalIn"] - raw["internalOut"],
                "international balance": raw["internationalBalance"] == international_in_total - international_out_total,
                "total population change in": raw["totalChangeIn"] == raw["births"] + raw["internalIn"] + international_in_total,
                "total population change out": raw["totalChangeOut"] == raw["deaths"] + raw["internalOut"] + international_out_total,
                "total population change balance": raw["totalChangeBalance"] == raw["totalChangeIn"] - raw["totalChangeOut"],
                "population change decomposition": raw["totalChangeBalance"] == raw["naturalBalance"] + raw["internalBalance"] + raw["internationalBalance"],
                "population end": raw["populationEnd"] == raw["populationStart"] + raw["totalChangeBalance"] + raw["statisticalAdjustment"],
                "growth": raw["growth"] == raw["populationEnd"] - raw["populationStart"],
                "population at 1 January": raw["populationStart"] == population_by_id[code][population_index],
                "population next 1 January": raw["populationEnd"] == population_by_id[code][next_population_index],
            }
            failed = [label for label, valid in checks.items() if not valid]
            if failed:
                raise SystemExit(f"{year}/{code}: failed checks {failed}; values={values}")
            target = municipal_raw[code]
            for field, value in raw.items():
                target[field].append(value)

        # Official region rows are validated against the harmonised municipal data.
        for region, aggregate_code in REGION_CODES.items():
            reconcile_geography(
                year,
                region,
                [code for code, item in municipality_by_id.items() if item["region"] == region],
                aggregated,
                aggregate_rows.get(int(aggregate_code)),
                validation_notes,
            )

        # Province rows follow historical membership before 2024; only 2024–2025
        # align with the current 565 municipal boundaries.
        if year >= 2024:
            for province, aggregate_code in PROVINCE_CODES.items():
                reconcile_geography(
                    year,
                    province,
                    [code for code, item in municipality_by_id.items() if item["province"] == province],
                    aggregated,
                    aggregate_rows.get(int(aggregate_code)),
                    validation_notes,
                )

        belgium_raw.append(belgium_values)
        for region, aggregate_code in REGION_CODES.items():
            region_raw[region].append(aggregate_rows[int(aggregate_code)])
        for province, aggregate_code in PROVINCE_CODES.items():
            province_raw[province].append(aggregate_rows[int(aggregate_code)])

    workbook.close()

    municipality_records: list[dict[str, Any]] = []
    for code, item in sorted(municipality_by_id.items()):
        record: dict[str, Any] = {
            "id": code,
            "name": item["name"],
            "province": item["province"],
            "region": item["region"],
        }
        for output_field in OUTPUT_FIELDS:
            record[output_field] = []
        for index in range(len(YEARS)):
            values = [municipal_raw[code][field][index] for field in SOURCE_FIELDS]
            append_output(record, values)
        municipality_records.append(record)

    regions = []
    for region in REGION_CODES:
        regions.append(make_geography_record("region", region, region_raw[region]))

    provinces = []
    for province in PROVINCE_CODES:
        provinces.append(make_geography_record("province", province, province_raw[province]))

    belgium = make_geography_record("name", "België", belgium_raw)

    # The German-speaking Community has no separate Statbel row. Its net internal
    # balance and international flows can be summed from its nine municipalities;
    # municipal internal inflow/outflow cannot be aggregated without OD data.
    community_members = sorted(GERMAN_SPEAKING_COMMUNITY_CODES)
    community: dict[str, Any] = {"name": "Duitstalige Gemeenschap"}
    community_fields = (
        "internalMigrationBalanceByYear",
        "internationalImmigrationByYear",
        "internationalEmigrationByYear",
        "internationalMigrationBalanceByYear",
        "populationStartByYear",
        "populationEndByYear",
        "birthsByYear",
        "deathsByYear",
        "naturalBalanceByYear",
        "totalPopulationChangeBalanceByYear",
        "statisticalAdjustmentByYear",
    )
    for field in community_fields:
        community[field] = [
            sum(record[field][index] for record in municipality_records if record["id"] in community_members)
            for index in range(len(YEARS))
        ]

    output = {
        "metadata": {
            "source": "statbel",
            "sourcePageUrl": SOURCE_PAGE_URL,
            "sourceUrl": SOURCE_URL,
            "referencePeriod": "1992–2025",
            "frequency": "annual; calendar-year movements",
            "years": YEARS,
            "municipalityCount": 565,
            "rawMunicipalityCountsByYear": raw_counts,
            "internalMigrationDefinition": (
                "Internal migration records moves between Belgian municipalities. At municipality level, "
                "inflow/outflow counts moves into/out of that municipality. At region/province/Belgium level, "
                "inflow/outflow counts only movements crossing that aggregate boundary; movements within "
                "the aggregate cancel. Net balances are additive."
            ),
            "internationalImmigrationDefinition": (
                "Total international immigration is the sum of classic immigration, change of register in "
                "and re-registration."
            ),
            "internationalEmigrationDefinition": (
                "Total international emigration is the sum of classic emigration, change of register out "
                "and automatically deleted. Change-of-register-in data are available from 2000; "
                "change-of-register-out data are available from 2010. Source dashes before availability "
                "are treated as zero for the derived total."
            ),
            "movementUnitNote": (
                "These are registered migration/movement events during a calendar year, not necessarily "
                "unique persons; one person may contribute more than one movement."
            ),
            "municipalBoundaryNote": (
                "Municipal data are harmonised to the current 565 municipalities. The workbook contains "
                "589 municipalities in 1992–2017, 581 in 2018–2023 (the 2018 sheet already uses 2019 codes), "
                "and 565 in 2024–2025."
            ),
            "provinceBoundaryNote": (
                "Province aggregates are the official source rows. Before 2024 they follow historical "
                "province membership; 2024–2025 use current 565-municipality boundaries. Do not interpret "
                "the pre-2024 province series as fully harmonised to the 2025 provincial boundaries."
            ),
            "communityNote": (
                "The German-speaking Community is calculated from its nine current municipalities. "
                "Only net internal migration balance and international flows are aggregated; internal "
                "inflow/outflow cannot be derived without origin-destination data."
            ),
            "validationNotes": validation_notes,
            "validation": (
                "All 19,210 municipality/year start- and end-population values match the validated Statbel "
                "population series. Municipal flow identities and region aggregates reconcile. Province "
                "aggregates reconcile to current municipality boundaries for 2024–2025."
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
        f"Generated {OUTPUT_PATH.relative_to(ROOT)}: 565 municipalities × {len(YEARS)} years; "
        "population, migration-flow and geographic validations passed."
    )


if __name__ == "__main__":
    main()
