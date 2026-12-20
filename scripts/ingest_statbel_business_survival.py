#!/usr/bin/env python3
"""Import Statbel's annual VAT-registered enterprise survival rates."""
from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from pathlib import Path
from urllib.request import Request, urlopen
import zipfile

HISTORICAL_URL = "https://statbel.fgov.be/sites/default/files/files/opendata/TF_VAT_SURVIVAL/TF_VAT_SURVIVALS_2008.zip"
LATEST_URL = "https://statbel.fgov.be/sites/default/files/files/opendata/TF_VAT_SURVIVAL/TF_VAT_SURVIVALS_2025.zip"

REGIONS = {
    "02000": {"name": "Vlaanderen", "level": "region"},
    "03000": {"name": "Wallonië", "level": "region"},
    "04000": {"name": "Brussel", "level": "region"},
}
PROVINCES = {
    "10000": {"name": "Antwerpen", "regionCode": "02000"},
    "20001": {"name": "Vlaams-Brabant", "regionCode": "02000"},
    "30000": {"name": "West-Vlaanderen", "regionCode": "02000"},
    "40000": {"name": "Oost-Vlaanderen", "regionCode": "02000"},
    "70000": {"name": "Limburg", "regionCode": "02000"},
    "20002": {"name": "Waals-Brabant", "regionCode": "03000"},
    "50000": {"name": "Henegouwen", "regionCode": "03000"},
    "60000": {"name": "Luik", "regionCode": "03000"},
    "80000": {"name": "Luxemburg", "regionCode": "03000"},
    "90000": {"name": "Namen", "regionCode": "03000"},
}
ONE_YEAR_YEARS = tuple(range(2008, 2025))
FIVE_YEAR_YEARS = tuple(range(2008, 2021))


def download_rows(url: str) -> list[dict[str, str]]:
    request = Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
    with urlopen(request, timeout=120) as response:
        payload = response.read()
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        filename = next(name for name in archive.namelist() if name.lower().endswith(".txt"))
        content = archive.read(filename).decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(content), delimiter="|"))


def aggregate(rows: list[dict[str, str]], year: int, survival_column: str):
    provinces = defaultdict(lambda: [0, 0])
    regions = defaultdict(lambda: [0, 0])
    for row in rows:
        if int(row["CD_YEAR"]) != year:
            continue
        region_code = row["CD_RGN_REFNIS"]
        province_code = row["CD_PROV_REFNIS"]
        if region_code not in REGIONS:
            raise ValueError(f"Unexpected region code: {region_code!r}")
        first_registrations = int(row["MS_CNT_FIRST_REGISTRATIONS"] or 0)
        survivors = int(row[survival_column] or 0)
        if province_code:
            if province_code not in PROVINCES:
                raise ValueError(f"Unexpected province code: {province_code!r}")
            if PROVINCES[province_code]["regionCode"] != region_code:
                raise ValueError(f"Province/region mismatch: {province_code} / {region_code}")
            provinces[province_code][0] += first_registrations
            provinces[province_code][1] += survivors
        elif region_code != "04000":
            raise ValueError(f"Unexpected region-only row outside Brussels: {region_code}")
        regions[region_code][0] += first_registrations
        regions[region_code][1] += survivors
    return provinces, regions


def point(year: int, totals: list[int]) -> dict:
    first_registrations, survivors = totals
    if first_registrations <= 0:
        raise ValueError(f"No first registrations for cohort {year}")
    if survivors < 0 or survivors > first_registrations:
        raise ValueError(f"Invalid survival count for cohort {year}: {totals}")
    return {
        "year": year,
        "value": round(survivors / first_registrations * 100, 1),
        "firstRegistrations": first_registrations,
        "survivors": survivors,
    }


def main() -> None:
    historical_rows = download_rows(HISTORICAL_URL)
    latest_rows = download_rows(LATEST_URL)

    regions = {
        code: {**meta, "oneYear": [], "fiveYear": []}
        for code, meta in REGIONS.items()
    }
    provinces = {
        code: {**meta, "level": "province", "oneYear": [], "fiveYear": []}
        for code, meta in PROVINCES.items()
    }

    for year in range(2008, 2024):
        province_totals, region_totals = aggregate(historical_rows, year, "MS_CNT_SURV_YEAR_1")
        for code in PROVINCES:
            provinces[code]["oneYear"].append(point(year, province_totals[code]))
        for code in REGIONS:
            regions[code]["oneYear"].append(point(year, region_totals[code]))

    province_totals, region_totals = aggregate(latest_rows, 2024, "MS_CNT_SURV_YEAR_1")
    for code in PROVINCES:
        provinces[code]["oneYear"].append(point(2024, province_totals[code]))
    for code in REGIONS:
        regions[code]["oneYear"].append(point(2024, region_totals[code]))

    for year in FIVE_YEAR_YEARS:
        province_totals, region_totals = aggregate(historical_rows, year, "MS_CNT_SURV_YEAR_5")
        for code in PROVINCES:
            provinces[code]["fiveYear"].append(point(year, province_totals[code]))
        for code in REGIONS:
            regions[code]["fiveYear"].append(point(year, region_totals[code]))

    for collection in (regions, provinces):
        for geography in collection.values():
            if len(geography["oneYear"]) != len(ONE_YEAR_YEARS):
                raise ValueError(f"Incomplete one-year series for {geography['name']}")
            if len(geography["fiveYear"]) != len(FIVE_YEAR_YEARS):
                raise ValueError(f"Incomplete five-year series for {geography['name']}")

    # Cross-check published regional rates, allowing for Statbel rounding/revisions.
    expected = {
        ("02000", "oneYear"): 88.4,
        ("03000", "oneYear"): 89.9,
        ("04000", "oneYear"): 87.0,
        ("02000", "fiveYear"): 60.0,
        ("03000", "fiveYear"): 64.1,
        ("04000", "fiveYear"): 60.7,
    }
    for (code, horizon), expected_value in expected.items():
        actual = regions[code][horizon][-1]["value"]
        if abs(actual - expected_value) > 0.2:
            raise ValueError(f"Statbel cross-check failed for {code} {horizon}: {actual} vs {expected_value}")

    payload = {
        "metadata": {
            "oneYearCohortYears": list(ONE_YEAR_YEARS),
            "fiveYearCohortYears": list(FIVE_YEAR_YEARS),
            "latestOneYearCohortYear": 2024,
            "latestFiveYearCohortYear": 2020,
            "dataUnit": "Btw-plichtige juridische eenheden (VAT-registered legal units)",
            "oneYearDefinition": "Aantal eenheden uit de eerste-btw-registratiecohort dat na één jaar nog actief is, gedeeld door het aantal eerste registraties in die cohort.",
            "fiveYearDefinition": "Aantal eenheden uit de eerste-btw-registratiecohort dat na vijf jaar nog actief is, gedeeld door het aantal eerste registraties in die cohort.",
            "aggregationNote": "Teller en noemer worden afzonderlijk opgeteld over alle NACE-activiteiten, rechtsvormen en werknemersklassen; het percentage wordt daarna berekend. Gewesttotalen voor Vlaanderen en Wallonië zijn sommen van provinciale aantallen, niet gemiddelden van percentages. Brussel wordt rechtstreeks uit de gewestgegevens gehaald.",
            "geographyNote": "Statbel publiceert deze reeks per provincie en gewest, niet per gemeente of gemeenschap. De waarden zijn context voor de provincie/het gewest van een gemeente en geen gemeentecijfers.",
            "unitNote": "Dit zijn btw-plichtige juridische eenheden, niet vestigingen of werkplekken. De locatie verwijst naar de geregistreerde juridische eenheid en hoeft niet overeen te komen met de plaats waar werknemers effectief werken.",
            "classificationNote": "De cohorten 2008–2023 gebruiken de NACE-BEL 2008-bronversie. De cohort 2024 gebruikt de NACE-BEL 2025-bronversie. Behandel 2024 als een classificatie-/bronbreuk in de 1-jaarreeks.",
            "license": "Creative Commons Naamsvermelding 4.0 Internationaal (CC BY 4.0)",
            "licenseUrl": "https://creativecommons.org/licenses/by/4.0/",
            "sourceUrl": "https://statbel.fgov.be/en/open-data/survivals-vat-registered-enterprises",
            "historicalSourceUrl": HISTORICAL_URL,
            "latestSourceUrl": LATEST_URL,
            "methodologySourceUrl": "https://statbel.fgov.be/en/themes/enterprises/vat-registered-businesses/survivals-vat-registered-enterprises",
        },
        "regions": regions,
        "provinces": provinces,
    }

    output = Path(__file__).resolve().parents[1] / "src/data/generated/statbel-business-survival.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {output}: {len(regions)} regions, {len(provinces)} provinces, "
          f"{len(ONE_YEAR_YEARS)} one-year cohorts and {len(FIVE_YEAR_YEARS)} five-year cohorts.")


if __name__ == "__main__":
    main()
