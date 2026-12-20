#!/usr/bin/env python3
"""Import Statbel's annual acquisitions of Belgian nationality per municipality.

The source is an official Statbel XLSX. Install the optional import dependency
with "python -m pip install -r requirements-data-import.txt". This importer
preserves the current 565-municipality NIS nomenclature and validates all
published municipal, provincial, regional and Belgium totals before writing JSON.
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from tempfile import NamedTemporaryFile

from openpyxl import load_workbook

SOURCE_PAGE_URL = "https://statbel.fgov.be/en/themes/population/population-movement/changes-nationality"
SOURCE_URL = (
    "https://statbel.fgov.be/sites/default/files/files/documents/bevolking/"
    "5.7%20Nationaliteitswijzigingen/pop-naturalisation_NL.xlsx"
)
MUNICIPALITIES_PATH = Path("src/data/generated/municipalities.json")
OUTPUT_PATH = Path("src/data/generated/statbel-nationality-acquisitions-1992-2025.json")
USER_AGENT = "Mozilla/5.0 (compatible; BelgiumInsightDataImport/1.0)"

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


def download_source() -> bytes:
    request = urllib.request.Request(SOURCE_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def main() -> None:
    municipality_payload = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipalities = {str(item["id"]).zfill(5): item for item in municipality_payload}
    if len(municipalities) != 565:
        raise ValueError(f"Expected 565 current municipalities, found {len(municipalities)}")

    payload = download_source()
    with NamedTemporaryFile(suffix=".xlsx") as source_file:
        source_file.write(payload)
        source_file.flush()
        workbook = load_workbook(source_file.name, read_only=True, data_only=True)
        worksheet = workbook.active
        rows = list(worksheet.iter_rows(values_only=True))
        workbook.close()

    years = [int(value) for value in rows[1][2:]]
    if years != list(range(1992, 2026)):
        raise ValueError(f"Unexpected reference years: {years}")

    source_rows = {}
    for row in rows[2:]:
        if row[0] is None:
            continue
        code = str(row[0]).zfill(5)
        if code in source_rows:
            raise ValueError(f"Duplicate NIS code in source workbook: {code}")
        values = [int(value) if value is not None else None for value in row[2:]]
        source_rows[code] = {"name": str(row[1]), "values": values}

    municipality_codes = set(municipalities)
    aggregate_codes = {
        code for code in source_rows
        if code.endswith("000") or code in {"20001", "20002"}
    }
    source_municipality_codes = set(source_rows) - aggregate_codes
    missing = sorted(municipality_codes - source_municipality_codes)
    extra = sorted(source_municipality_codes - municipality_codes)
    if missing or extra:
        raise ValueError(f"Municipality coverage mismatch; missing={missing}, extra={extra}")

    if "01000" not in source_rows:
        raise ValueError("Missing Belgium aggregate (01000)")
    for code in REGION_CODES.values():
        if code not in source_rows:
            raise ValueError(f"Missing region aggregate: {code}")
    for code in PROVINCE_CODES.values():
        if code not in source_rows:
            raise ValueError(f"Missing province aggregate: {code}")

    for code in municipality_codes:
        values = source_rows[code]["values"]
        if len(values) != len(years) or any(value is None for value in values):
            raise ValueError(f"Missing annual values for municipality {code}")
        if any(value < 0 for value in values):
            raise ValueError(f"Negative annual value for municipality {code}")

    belgium_values = source_rows["01000"]["values"]
    region_values = {
        region: source_rows[code]["values"]
        for region, code in REGION_CODES.items()
    }
    province_values = {
        province: source_rows[code]["values"]
        for province, code in PROVINCE_CODES.items()
    }

    for index, year in enumerate(years):
        municipal_total = sum(source_rows[code]["values"][index] for code in municipality_codes)
        regional_total = sum(values[index] for values in region_values.values())
        if municipal_total != belgium_values[index]:
            raise ValueError(f"Municipal total does not reconcile with Belgium in {year}")
        if regional_total != belgium_values[index]:
            raise ValueError(f"Regional total does not reconcile with Belgium in {year}")

        for province, province_code in PROVINCE_CODES.items():
            member_codes = [
                code for code, item in municipalities.items()
                if item["province"] == province
            ]
            member_total = sum(source_rows[code]["values"][index] for code in member_codes)
            if member_total != province_values[province][index]:
                raise ValueError(f"Province {province} does not reconcile in {year}")

    generated = {
        "metadata": {
            "source": "Statbel",
            "sourcePageUrl": SOURCE_PAGE_URL,
            "sourceUrl": SOURCE_URL,
            "referencePeriod": "1992–2025",
            "frequency": "annual",
            "unit": "persons per year",
            "latestYear": 2025,
            "geography": "565 municipalities, 10 provinces, 3 regions and Belgium",
            "definition": (
                "A nationality change is recorded when the nationality registered in "
                "National Register information type 031 changes for a person whose "
                "nationality was previously registered. The series includes multiple "
                "legal routes to Belgian nationality and is not synonymous with "
                "naturalisation alone. Acquisitions without a prior nationality "
                "registration are excluded."
            ),
            "scopeNote": (
                "This workbook records acquisitions of Belgian nationality only; "
                "losses of Belgian nationality are not included. All years are "
                "published under the current 565-municipality NIS code set."
            ),
            "methodologyNote": (
                "Municipal, provincial, regional and Belgium totals reconcile for "
                "every year from 1992 through 2025. Municipal values are counts of "
                "persons acquiring Belgian nationality during the reference year."
            ),
            "license": "Statbel Open Data; free commercial and non-commercial reuse with attribution.",
        },
        "years": years,
        "municipalities": [
            {
                "id": code,
                "name": municipalities[code]["name"],
                "province": municipalities[code]["province"],
                "region": municipalities[code]["region"],
                "values": source_rows[code]["values"],
            }
            for code in sorted(municipality_codes)
        ],
        "provinces": [
            {
                "id": code,
                "name": source_rows[code]["name"],
                "province": province,
                "values": source_rows[code]["values"],
            }
            for province, code in PROVINCE_CODES.items()
        ],
        "regions": [
            {
                "id": code,
                "name": source_rows[code]["name"],
                "region": region,
                "values": source_rows[code]["values"],
            }
            for region, code in REGION_CODES.items()
        ],
        "belgium": {
            "id": "01000",
            "name": "België",
            "values": belgium_values,
        },
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(generated, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(
        f"Imported {len(municipalities)} municipalities, {len(years)} years; "
        f"Belgium 2025 = {belgium_values[-1]:,} persons."
    )


if __name__ == "__main__":
    main()
