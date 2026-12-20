#!/usr/bin/env python3
"""Import Statbel's municipal population by nationality (1992–2026).

The raw workbook uses year-specific municipal codes. This importer applies the
same official 2019 and 2025 REFNIS crosswalk as ingest_statbel_population.py,
then verifies every municipality/year total against the existing harmonised
Statbel population series before writing the generated dataset.
"""
from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
POPULATION_PATH = ROOT / "src/data/generated/statbel-population-1992-2026.json"
OUTPUT_PATH = ROOT / "src/data/generated/statbel-nationality-population-1992-2026.json"
SOURCE_PAGE_URL = "https://statbel.fgov.be/en/themes/population/structure-population"
SOURCE_URL = (
    "https://statbel.fgov.be/sites/default/files/files/documents/bevolking/"
    "5.1%20Structuur%20van%20de%20bevolking/popstranger-1992-nl.xlsx"
)
YEARS = list(range(1992, 2027))

# Old municipality NIS codes valid through 2018 -> NIS codes valid from 2019.
MAP_2018_TO_2019: dict[str, str] = {}
MERGERS_2019 = {
    "45068": ["45017", "45057"],             # Kruisem
    "44085": ["44072", "44080", "44036"],    # Lievegem
    "72042": ["72040", "71047"],             # Oudsbergen
    "72043": ["72025", "72029"],             # Pelt
    "12041": ["12030", "12034"],             # Puurs-Sint-Amands
    "44083": ["44011", "44049"],             # Deinze
    "44084": ["44001", "44029"],             # Aalter
}
for new_code, old_codes in MERGERS_2019.items():
    for old_code in old_codes:
        MAP_2018_TO_2019[old_code] = new_code

# Administrative NIS-code changes in 2019 where municipal boundaries did not merge.
MAP_2018_TO_2019.update({
    "55022": "58001",  # La Louvière
    "56011": "58002",  # Binche
    "56085": "58003",  # Estinnes
    "56087": "58004",  # Morlanwelz
    "52063": "55085",  # Seneffe
    "52043": "55086",  # Manage
    "55010": "51067",  # Enghien
    "55039": "51068",  # Silly
    "55023": "51069",  # Lessines
    "54007": "57096",  # Mouscron
    "54010": "57097",  # Comines-Warneton
})

# Municipality NIS codes valid from 2019 through 2024 -> current 2025 codes.
MAP_2019_TO_2025: dict[str, str] = {}
MERGERS_2025 = {
    "11002": ["11002", "11007"],            # Antwerpen + Borsbeek
    "23106": ["23023", "23024", "23032"],   # Pajottegem
    "37021": ["37012", "37018"],            # Wingene + Ruiselede
    "37022": ["37007", "37015"],            # Tielt + Meulebeke
    "44086": ["44012", "44048"],            # Nazareth-De Pinte
    "44087": ["44034", "44073"],            # Lochristi + Wachtebeke
    "44088": ["44040", "44043"],            # Merelbeke-Melle
    "46029": ["46014", "44045"],            # Lokeren + Moerbeke
    "46030": ["46003", "46013", "11056"],   # Beveren-Kruibeke-Zwijndrecht
    "71071": ["71069", "71057"],            # Tessenderlo-Ham
    "71072": ["71022", "73040"],            # Hasselt + Kortessem
    "73110": ["73006", "73032"],            # Bilzen-Hoeselt
    "73111": ["73009", "73083"],            # Tongeren-Borgloon
    "82039": ["82003", "82005"],            # Bastogne + Bertogne
}
for new_code, old_codes in MERGERS_2025.items():
    for old_code in old_codes:
        MAP_2019_TO_2025[old_code] = new_code

PROVINCE_CODES = {
    "Antwerpen": "10000",
    "Vlaams-Brabant": "20001",
    "Waals-Brabant": "20002",
    "West-Vlaanderen": "30000",
    "Oost-Vlaanderen": "40000",
    "Henegouwen": "50000",
    "Luik": "60000",
    "Limburg": "70000",
    "Luxemburg": "80000",
    "Namen": "90000",
}
REGION_CODES = {
    "Vlaanderen": "02000",
    "Wallonië": "03000",
    "Brussel": "04000",
}
GERMAN_SPEAKING_COMMUNITY_CODES = {
    "63001", "63012", "63087", "63013", "63023",
    "63040", "63048", "63061", "63067",
}
AGGREGATE_SPECIAL_CODES = {"03001", "20001", "20002"}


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


def make_series(values: list[dict[str, int]]) -> dict[str, list[int | float]]:
    totals = [item["total"] for item in values]
    belgian = [item["belgian"] for item in values]
    non_belgian = [item["total"] - item["belgian"] for item in values]
    shares = [
        round((foreign / total) * 100, 6) if total else 0
        for total, foreign in zip(totals, non_belgian)
    ]
    return {
        "totalPopulationByYear": totals,
        "belgianPopulationByYear": belgian,
        "nonBelgianPopulationByYear": non_belgian,
        "nonBelgianShareByYear": shares,
    }


def main() -> None:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_by_id = {str(item["id"]).zfill(5): item for item in municipalities}
    current_ids = set(municipality_by_id)
    if len(current_ids) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(current_ids)}")
    if not GERMAN_SPEAKING_COMMUNITY_CODES.issubset(current_ids):
        raise SystemExit("German-speaking Community municipality codes do not match the current catalogue.")

    population_data = json.loads(POPULATION_PATH.read_text(encoding="utf-8"))
    population_years = population_data["metadata"]["years"]
    if population_years != YEARS:
        raise SystemExit("Existing harmonised population series has unexpected years.")
    population_by_id = {item["id"]: item["populationByYear"] for item in population_data["municipalities"]}
    if set(population_by_id) != current_ids:
        raise SystemExit("Existing population series does not match the current municipality catalogue.")

    request = urllib.request.Request(
        SOURCE_URL,
        headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"},
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        if response.status != 200:
            raise SystemExit(f"Statbel download returned HTTP {response.status}")
        workbook_bytes = response.read()
    if len(workbook_bytes) < 1_000_000:
        raise SystemExit(f"Downloaded workbook is unexpectedly small: {len(workbook_bytes)} bytes")

    temp_path = ROOT / ".statbel-nationality-population-1992-2026.xlsx"
    temp_path.write_bytes(workbook_bytes)
    try:
        workbook = load_workbook(temp_path, read_only=True, data_only=True)
        municipality_values = {
            code: {"total": [], "belgian": []}
            for code in current_ids
        }
        belgium_values: list[dict[str, int]] = []
        region_values = {name: [] for name in REGION_CODES}
        community_values: list[dict[str, int]] = []
        raw_municipality_counts: dict[str, int] = {}
        province_values = {
            name: {"total": [], "belgian": []}
            for name in PROVINCE_CODES
        }

        for year_index, year in enumerate(YEARS):
            sheet_name = str(year)
            if sheet_name not in workbook.sheetnames:
                raise SystemExit(f"Missing Statbel worksheet: {sheet_name}")
            sheet = workbook[sheet_name]

            header_row_index = None
            headers: list[str] = []
            for row_index, row in enumerate(sheet.iter_rows(values_only=True), start=1):
                values = [str(value).strip() if value is not None else "" for value in row]
                if all(label in values for label in ("NIS-Code", "Woonplaats", "TOTAAL", "België")):
                    header_row_index = row_index
                    headers = values
                    break
            if header_row_index is None:
                raise SystemExit(f"Could not locate the nationality header in worksheet {year}")

            columns = {
                "code": headers.index("NIS-Code"),
                "name": headers.index("Woonplaats"),
                "total": headers.index("TOTAAL"),
                "belgian": headers.index("België"),
            }
            gender_column = 2
            source_aggregates: dict[str, dict[str, Any]] = {}
            aggregated: dict[str, dict[str, int]] = {}
            source_municipality_codes: set[str] = set()

            for row in sheet.iter_rows(
                min_row=header_row_index + 1,
                max_row=sheet.max_row,
                max_col=max(max(columns.values()), gender_column) + 1,
                values_only=True,
            ):
                if len(row) <= gender_column or row[gender_column] != "TOTAAL":
                    continue
                source_code = as_code(row[columns["code"]])
                if not source_code:
                    continue
                if row[columns["total"]] is None or row[columns["belgian"]] is None:
                    raise SystemExit(f"Missing nationality population value for NIS {source_code} in {year}")
                total = int(row[columns["total"]])
                belgian = int(row[columns["belgian"]])
                if total < 0 or belgian < 0 or belgian > total:
                    raise SystemExit(f"Invalid population values for NIS {source_code} in {year}")
                record = {"total": total, "belgian": belgian}

                if source_code.endswith("000") or source_code in AGGREGATE_SPECIAL_CODES:
                    source_aggregates[source_code] = {
                        **record,
                        "name": str(row[columns["name"]]),
                    }
                    continue

                source_municipality_codes.add(source_code)
                target_code = current_code(source_code, year)
                if target_code not in current_ids:
                    raise SystemExit(
                        f"Unexpected municipality code {source_code} -> {target_code} in {year}; "
                        "the official REFNIS crosswalk needs review."
                    )
                target = aggregated.setdefault(target_code, {"total": 0, "belgian": 0})
                target["total"] += total
                target["belgian"] += belgian

            if set(aggregated) != current_ids or len(aggregated) != 565:
                missing = sorted(current_ids - set(aggregated))
                extra = sorted(set(aggregated) - current_ids)
                raise SystemExit(
                    f"{year}: expected 565 harmonised municipalities; got {len(aggregated)}. "
                    f"Missing: {missing[:20]}; unexpected: {extra[:20]}"
                )
            raw_municipality_counts[str(year)] = len(source_municipality_codes)
            expected_raw_count = 589 if year <= 2018 else 581 if year <= 2024 else 565
            if len(source_municipality_codes) != expected_raw_count:
                raise SystemExit(
                    f"{year}: expected {expected_raw_count} raw municipalities, "
                    f"found {len(source_municipality_codes)}"
                )
            raw_municipality_counts[str(year)] = len(source_municipality_codes)
            expected_raw_count = 589 if year <= 2018 else 581 if year <= 2024 else 565
            if len(source_municipality_codes) != expected_raw_count:
                raise SystemExit(
                    f"{year}: expected {expected_raw_count} raw municipalities, "
                    f"found {len(source_municipality_codes)}"
                )

            if "01000" not in source_aggregates:
                raise SystemExit(f"Belgium aggregate missing in {year}")
            belgium = source_aggregates["01000"]
            municipal_total = sum(item["total"] for item in aggregated.values())
            municipal_belgian = sum(item["belgian"] for item in aggregated.values())
            if municipal_total != belgium["total"] or municipal_belgian != belgium["belgian"]:
                raise SystemExit(f"Municipal totals do not reconcile with Belgium in {year}")

            # Lock the nationality crosswalk to the already validated population series.
            for code, item in aggregated.items():
                expected_population = population_by_id[code][year_index]
                if item["total"] != expected_population:
                    raise SystemExit(
                        f"Population cross-check failed for {code} in {year}: "
                        f"nationality workbook={item['total']}, population series={expected_population}"
                    )
                municipality_values[code]["total"].append(item["total"])
                municipality_values[code]["belgian"].append(item["belgian"])

            # Published region totals must reconcile to the harmonised current municipalities.
            for region, aggregate_code in REGION_CODES.items():
                if aggregate_code not in source_aggregates:
                    raise SystemExit(f"Missing published region aggregate {aggregate_code} in {year}")
                members = [
                    code for code, municipality in municipality_by_id.items()
                    if municipality["region"] == region
                ]
                total = sum(aggregated[code]["total"] for code in members)
                belgian = sum(aggregated[code]["belgian"] for code in members)
                published = source_aggregates[aggregate_code]
                if total != published["total"] or belgian != published["belgian"]:
                    raise SystemExit(f"Region {region} does not reconcile with Statbel in {year}")
                region_values[region].append({"total": total, "belgian": belgian})

            # The workbook provides the German-speaking Community as code 03001.
            if "03001" not in source_aggregates:
                raise SystemExit(f"German-speaking Community aggregate missing in {year}")
            community_total = sum(aggregated[code]["total"] for code in GERMAN_SPEAKING_COMMUNITY_CODES)
            community_belgian = sum(aggregated[code]["belgian"] for code in GERMAN_SPEAKING_COMMUNITY_CODES)
            published_community = source_aggregates["03001"]
            if community_total != published_community["total"] or community_belgian != published_community["belgian"]:
                raise SystemExit(f"German-speaking Community does not reconcile in {year}")
            community_values.append({
                "total": community_total,
                "belgian": community_belgian,
            })

            # Reaggregate provinces to the current 2025 municipal/provincial geography.
            for province in PROVINCE_CODES:
                members = [
                    code for code, municipality in municipality_by_id.items()
                    if municipality["province"] == province
                ]
                total = sum(aggregated[code]["total"] for code in members)
                belgian = sum(aggregated[code]["belgian"] for code in members)
                if year >= 2025:
                    published = source_aggregates.get(PROVINCE_CODES[province])
                    if not published or total != published["total"] or belgian != published["belgian"]:
                        raise SystemExit(f"Province {province} does not reconcile in {year}")
                province_values[province]["total"].append(total)
                province_values[province]["belgian"].append(belgian)

            belgium_values.append({"total": belgium["total"], "belgian": belgium["belgian"]})
            print(
                f"{year}: 565 current municipalities; "
                f"total {municipal_total:,}; non-Belgian {municipal_total - municipal_belgian:,}"
            )

        workbook.close()
    finally:
        temp_path.unlink(missing_ok=True)

    municipality_output = []
    for code in sorted(current_ids):
        item = municipality_by_id[code]
        values = municipality_values[code]
        municipality_output.append({
            "id": code,
            "name": item["name"],
            "province": item["province"],
            "region": item["region"],
            **make_series([
                {"total": total, "belgian": belgian}
                for total, belgian in zip(values["total"], values["belgian"])
            ]),
        })

    province_output = []
    for province, code in PROVINCE_CODES.items():
        values = province_values[province]
        province_output.append({
            "id": code,
            "name": f"Provincie {province}",
            "province": province,
            **make_series([
                {"total": total, "belgian": belgian}
                for total, belgian in zip(values["total"], values["belgian"])
            ]),
        })

    region_output = []
    for region, code in REGION_CODES.items():
        values = region_values[region]
        region_output.append({
            "id": code,
            "name": {"Vlaanderen": "Vlaams Gewest", "Wallonië": "Waals Gewest", "Brussel": "Brussels Hoofdstedelijk Gewest"}[region],
            "region": region,
            **make_series(values),
        })

    result = {
        "metadata": {
            "datasetId": "statbel-nationality-population-1992-2026",
            "title": "Bevolking naar nationaliteit per gemeente, 1992–2026",
            "publisher": "Statbel (Algemene Directie Statistiek - Statistics Belgium)",
            "sourcePageUrl": SOURCE_PAGE_URL,
            "sourceUrl": SOURCE_URL,
            "referencePeriod": "Population on 1 January, 1992–2026",
            "frequency": "annual",
            "unit": "persons and percentage of total population",
            "latestYear": 2026,
            "geography": "565 municipalities harmonised to 2025 REFNIS; 10 current provinces; 3 regions; German-speaking Community; Belgium",
            "municipalBoundaryNote": (
                "The raw workbook uses year-specific municipality codes (589 in 1992–2018, "
                "581 in 2019–2024 and 565 in 2025–2026). Historical municipal values are "
                "reaggregated to the current 565 municipalities using Statbel's official "
                "2019 and 2025 REFNIS crosswalks, the same crosswalk used by the existing "
                "municipal population series."
            ),
            "definition": (
                "Non-Belgian population is total resident population minus residents with "
                "Belgian nationality. This measures current nationality, not country of "
                "birth or migration background; dual nationals with Belgian nationality "
                "are counted as Belgian."
            ),
            "communityNote": (
                "Statbel publishes the German-speaking Community aggregate (9 municipalities). "
                "No Flemish or French Community total is inferred from municipality data."
            ),
            "validation": (
                "All 565 municipality/year totals match the existing harmonised Statbel "
                "population dataset exactly. Municipal and regional totals reconcile to "
                "Belgium for every year; the German-speaking Community reconciles to its "
                "nine municipalities for every year; current-province aggregates reconcile "
                "to published Statbel province totals in 2025 and 2026."
            ),
            "rawMunicipalityCountsByYear": raw_municipality_counts,
            "license": "Statbel Open Data; free commercial and non-commercial reuse with attribution.",
            "retrievedAt": datetime.now(timezone.utc).isoformat(),
        },
        "years": YEARS,
        "municipalities": municipality_output,
        "provinces": province_output,
        "regions": region_output,
        "community": {
            "id": "03001",
            "name": "Duitstalige Gemeenschap",
            "community": "Duitstalige Gemeenschap",
            **make_series(community_values),
        },
        "belgium": {
            "id": "01000",
            "name": "België",
            **make_series(belgium_values),
        },
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(
        f"Downloaded {len(workbook_bytes):,} bytes; validated {len(municipality_output)} "
        f"municipalities across {len(YEARS)} years. "
        f"Belgium 2026 non-Belgian population: {belgium_values[-1]['total'] - belgium_values[-1]['belgian']:,}."
    )
    print(f"Output: {OUTPUT_PATH.relative_to(ROOT)} ({OUTPUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
