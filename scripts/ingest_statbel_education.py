#!/usr/bin/env python3
"""Import Statbel educational attainment and regional education indicators."""
from __future__ import annotations

import json
import re
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
OUTPUT_PATH = ROOT / "src/data/generated/statbel-education-2011-2025.json"

SOURCES = {
    "attainment": "https://statbel.fgov.be/sites/default/files/files/documents/Census2021/T01_EDU4_BE_2564_NL.XLSX",
    "earlySchoolLeavers": "https://statbel.fgov.be/sites/default/files/files/documents/Werk%20%26%20opleiding/9.3%20Opleidingen%20onderwijs/9.3.3%20Vroegtijdige%20schoolverlaters/LFS_Early_leavers_Statbel_NL.xlsx",
    "neet": "https://statbel.fgov.be/sites/default/files/files/documents/Werk%20%26%20opleiding/9.3%20Opleidingen%20onderwijs/NEET/LFS_NEET_Statbel_NL.xlsx",
    "lifelongLearning": "https://statbel.fgov.be/sites/default/files/files/documents/Werk%20%26%20opleiding/9.3%20Opleidingen%20onderwijs/9.3.6%20Levenslang%20leren/LLL_nl.xlsx",
}

# The 2011–2023 attainment workbook uses the 2021 municipal geography (581 units).
# Map those 2021 REFNIS codes to the current 2025 municipal geography (565 units).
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
MAP_2019_TO_2025 = {
    old_code: new_code
    for new_code, old_codes in MERGERS_2025.items()
    for old_code in old_codes
}

PROVINCE_CODES = {
    "10000": "Antwerpen",
    "20001": "Vlaams-Brabant",
    "20002": "Waals-Brabant",
    "30000": "West-Vlaanderen",
    "40000": "Oost-Vlaanderen",
    "50000": "Henegouwen",
    "60000": "Luik",
    "70000": "Limburg",
    "80000": "Luxemburg",
    "90000": "Namen",
}
REGION_CODES = {
    "02000": "Vlaanderen",
    "03000": "Wallonië",
    "04000": "Brussel",
}
REGION_LABELS = {
    "Vlaams Gewest": "Vlaanderen",
    "Waals Gewest": "Wallonië",
    "Brussels Hoofdstedelijk Gewest": "Brussel",
}
REGION_ORDER = ("Vlaanderen", "Wallonië", "Brussel")
PROVINCE_REGION = {
    "Antwerpen": "Vlaanderen",
    "Vlaams-Brabant": "Vlaanderen",
    "West-Vlaanderen": "Vlaanderen",
    "Oost-Vlaanderen": "Vlaanderen",
    "Limburg": "Vlaanderen",
    "Waals-Brabant": "Wallonië",
    "Henegouwen": "Wallonië",
    "Luik": "Wallonië",
    "Luxemburg": "Wallonië",
    "Namen": "Wallonië",
}
ATTAINMENT_YEARS = list(range(2011, 2024))
CATEGORY_KEYS = ("noOrPrimary", "lowerSecondary", "upperSecondary", "higher", "unknown", "total")


def download_workbook(url: str):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; BelgiumDataAtlas/1.0)"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
    if len(payload) < 10_000:
        raise RuntimeError(f"Unexpectedly small Statbel workbook from {url}: {len(payload)} bytes")
    return load_workbook(__import__("io").BytesIO(payload), read_only=True, data_only=True)


def code_string(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return f"{int(value):05d}"
    return str(value).strip().zfill(5)


def integer(value: Any) -> int:
    if value is None:
        return 0
    number = float(value)
    if number < 0 or not number.is_integer():
        raise ValueError(f"Expected non-negative integer count, received {value!r}")
    return int(number)


def parse_year(value: Any) -> int | None:
    if value is None:
        return None
    match = re.match(r"\s*(\d{4})", str(value))
    return int(match.group(1)) if match else None


def counts_from_row(row: tuple[Any, ...]) -> dict[str, int]:
    if len(row) < 9:
        raise RuntimeError(f"Unexpected education table row: {row}")
    values = {
        "noOrPrimary": integer(row[3]),
        "lowerSecondary": integer(row[4]),
        "upperSecondary": integer(row[5]),
        "higher": integer(row[6]),
        "unknown": integer(row[7]),
        "total": integer(row[8]),
    }
    if sum(values[key] for key in CATEGORY_KEYS[:-1]) != values["total"]:
        raise RuntimeError(f"Education categories do not add up to total: {values}")
    return values


def add_counts(target: dict[str, int], source: dict[str, int]) -> None:
    for key in CATEGORY_KEYS:
        target[key] += source[key]


def attainment_point(year: int, counts: dict[str, int]) -> dict[str, Any]:
    low = counts["noOrPrimary"] + counts["lowerSecondary"]
    medium = counts["upperSecondary"]
    high = counts["higher"]
    unknown = counts["unknown"]
    total = counts["total"]
    known = low + medium + high
    if known <= 0 or total <= 0:
        raise RuntimeError(f"Empty educational-attainment denominator in {year}: {counts}")
    return {
        "year": year,
        "low": low,
        "medium": medium,
        "high": high,
        "unknown": unknown,
        "total": total,
        "knownTotal": known,
        "lowShare": round(low / known * 100, 1),
        "mediumShare": round(medium / known * 100, 1),
        "highShare": round(high / known * 100, 1),
        "unknownShare": round(unknown / total * 100, 1),
    }


def read_attainment_sheet(workbook, year: int, municipality_by_id: dict[str, dict[str, Any]]):
    current_ids = set(municipality_by_id)
    sheet = next((name for name in workbook.sheetnames if "BE_EDU4_2564" in name and name.endswith(f"_{year}")), None)
    if sheet is None:
        raise RuntimeError(f"Missing education attainment sheet for {year}")
    rows = list(workbook[sheet].iter_rows(values_only=True))
    municipality_counts: dict[str, dict[str, int]] = defaultdict(lambda: {key: 0 for key in CATEGORY_KEYS})
    source_municipality_province_counts: dict[str, dict[str, int]] = defaultdict(lambda: {key: 0 for key in CATEGORY_KEYS})
    source_provinces: dict[str, dict[str, int]] = {}
    source_regions: dict[str, dict[str, int]] = {}
    source_belgium = None
    source_municipality_codes: set[str] = set()
    current_code = ""
    current_name = ""

    for row in rows:
        if row and row[0] is not None and str(row[0]).strip():
            current_code = code_string(row[0])
            current_name = str(row[1]).strip() if len(row) > 1 and row[1] is not None else ""
        if len(row) < 9 or str(row[2]).strip().lower() != "totaal" or not current_code:
            continue
        counts = counts_from_row(row)
        if current_code in PROVINCE_CODES:
            source_provinces[PROVINCE_CODES[current_code]] = counts
        elif current_code in REGION_CODES:
            source_regions[REGION_CODES[current_code]] = counts
        elif current_code == "01000":
            source_belgium = counts
        elif not current_name.startswith("Arrondissement ") and current_name != "België" and not current_name.endswith("Gewest") and not current_name.startswith("Provincie "):
            if not (len(current_code) == 5 and current_code.isdigit()):
                raise RuntimeError(f"{year}: unexpected municipal REFNIS code {current_code!r} ({current_name})")
            source_municipality_codes.add(current_code)
            target_code = MAP_2019_TO_2025.get(current_code, current_code)
            if target_code not in municipality_by_id:
                raise RuntimeError(f"{year}: source municipality {current_code} maps to unknown current municipality {target_code}")
            add_counts(municipality_counts[target_code], counts)
            # Zwijndrecht (11056) is transferred from Antwerp to the new
            # Beveren-Kruibeke-Zwijndrecht municipality in East Flanders in 2025.
            # Validate source province totals using the original location, not
            # the municipality's new province.
            source_province = "Antwerpen" if current_code == "11056" else municipality_by_id[target_code].get("province")
            if source_province and municipality_by_id[target_code]["region"] != "Brussel":
                add_counts(source_municipality_province_counts[source_province], counts)

    if len(source_municipality_codes) != 581:
        raise RuntimeError(
            f"{year}: expected 581 source municipalities; found {len(source_municipality_codes)}"
        )
    if set(municipality_counts) != set(current_ids):
        missing = sorted(set(current_ids) - set(municipality_counts))
        extra = sorted(set(municipality_counts) - set(current_ids))
        raise RuntimeError(f"{year}: 565-municipality mapping failed. Missing={missing}, extra={extra}")
    if source_belgium is None or set(source_regions) != set(REGION_ORDER) or set(source_provinces) != set(PROVINCE_REGION):
        raise RuntimeError(f"{year}: missing official Belgium, region or province totals")
    if dict(source_municipality_province_counts) != source_provinces:
        mismatches = {
            province: {"municipalities": source_municipality_province_counts.get(province), "statbel": source_provinces.get(province)}
            for province in PROVINCE_REGION
            if source_municipality_province_counts.get(province) != source_provinces.get(province)
        }
        raise RuntimeError(f"{year}: original-geography municipal sums do not reconcile with Statbel province totals: {mismatches}")

    return dict(municipality_counts), dict(source_municipality_province_counts), source_provinces, source_regions, source_belgium


def parse_fraction(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return round(float(value) * 100, 1)


def parse_lfs_region_sheet(workbook, sheet_name: str, sex_sheet_name: str, breaks: list[int], age_range: str, definition: str, source_url: str):
    rows = list(workbook[sheet_name].iter_rows(values_only=True))
    header = rows[2]
    years = [parse_year(value) for value in header[2:]]
    years = [year for year in years if year is not None]
    region_values = {region: [] for region in REGION_ORDER}
    current_region = None

    for row in rows[3:]:
        label = str(row[0]).strip() if row and row[0] is not None else ""
        if label in REGION_LABELS:
            current_region = REGION_LABELS[label]
        if len(row) > 1 and str(row[1]).strip() == "Totaal" and current_region:
            values = [parse_fraction(value) for value in row[2:2 + len(years)]]
            if len(values) != len(years):
                raise RuntimeError(f"{sheet_name}: regional series length mismatch for {current_region}")
            region_values[current_region] = [
                {"year": year, "value": values[index]}
                for index, year in enumerate(years)
            ]

    if any(not region_values[region] for region in REGION_ORDER):
        raise RuntimeError(f"{sheet_name}: missing one or more regional series")

    national_rows = list(workbook[sex_sheet_name].iter_rows(values_only=True))
    national_header = national_rows[2]
    national_years = [parse_year(value) for value in national_header[1:]]
    national_years = [year for year in national_years if year is not None]
    total_row = next(row for row in national_rows[3:] if row and str(row[0]).strip() == "Totaal")
    national_values = [parse_fraction(value) for value in total_row[1:1 + len(national_years)]]
    return {
        "ageRange": age_range,
        "definition": definition,
        "years": years,
        "regions": [{"name": region, "values": region_values[region]} for region in REGION_ORDER],
        "belgium": [{"year": year, "value": national_values[index]} for index, year in enumerate(national_years)],
        "breakYears": breaks,
        "latestRegionalYear": max(
            point["year"]
            for values in region_values.values()
            for point in values
            if point["value"] is not None
        ),
        "sourceUrl": source_url,
    }


def parse_lifelong_learning(workbook):
    rows = list(workbook["Tab 1C"].iter_rows(values_only=True))
    years = [parse_year(value) for value in rows[3][2:]]
    years = [year for year in years if year is not None]
    region_values = {region: [] for region in REGION_ORDER}
    current_region = None
    region_header = next(
        (index for index, row in enumerate(rows) if row and str(row[0]).strip() == "... naar gewest"),
        None,
    )
    if region_header is None:
        raise RuntimeError("Tab 1C: no region-of-residence section found")
    for row in rows[region_header + 3:]:
        label = str(row[0]).strip() if row and row[0] is not None else ""
        if label.startswith("...") and label != "... naar gewest":
            break
        if label in REGION_LABELS:
            current_region = REGION_LABELS[label]
        if len(row) > 1 and str(row[1]).strip() == "Ja" and current_region:
            values = [None if value is None else round(float(value), 1) for value in row[2:2 + len(years)]]
            if len(values) != len(years):
                raise RuntimeError(f"Tab 1C: regional series length mismatch for {current_region}")
            region_values[current_region] = [
                {"year": year, "value": values[index]}
                for index, year in enumerate(years)
            ]

    if any(not region_values[region] for region in REGION_ORDER):
        raise RuntimeError("Tab 1C: missing regional lifelong-learning series")

    national_rows = list(workbook["Tab 1A"].iter_rows(values_only=True))
    national_years = [parse_year(value) for value in national_rows[2][1:]]
    national_years = [year for year in national_years if year is not None]
    total_row = next(row for row in national_rows[3:] if row and str(row[0]).strip() == "Totaal")
    yes_row = next(row for row in national_rows[3:] if row and str(row[0]).strip() == "Ja")
    national_values = [
        round(integer(yes_row[index + 1]) / integer(total_row[index + 1]) * 100, 1)
        for index in range(len(national_years))
    ]
    return {
        "ageRange": "25–64 jaar",
        "definition": "Aandeel 25- tot 64-jarigen dat in de afgelopen 12 maanden formeel of niet-formeel onderwijs of een opleiding volgde. Zelfstudie en informeel leren zijn uitgesloten.",
        "years": years,
        "regions": [{"name": region, "values": region_values[region]} for region in REGION_ORDER],
        "belgium": [{"year": year, "value": national_values[index]} for index, year in enumerate(national_years)],
        "breakYears": [2024],
        "latestRegionalYear": 2025,
        "sourceUrl": SOURCES["lifelongLearning"],
        "sourcePage": "https://statbel.fgov.be/nl/themas/werk-opleiding/opleidingen-en-onderwijs/levenslang-leren",
    }


def main():
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_by_id = {str(item["id"]).zfill(5): item for item in municipalities}
    current_ids = set(municipality_by_id)
    if len(current_ids) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(current_ids)}")
    attainment_workbook = download_workbook(SOURCES["attainment"])
    municipality_series = {code: [] for code in current_ids}
    province_series = {name: [] for name in PROVINCE_REGION}
    region_series = {name: [] for name in REGION_ORDER}
    belgium_series = []
    validation = []

    for year in ATTAINMENT_YEARS:
        counts, source_municipality_counts, source_provinces, source_regions, source_belgium = read_attainment_sheet(
            attainment_workbook, year, municipality_by_id
        )
        province_counts = {name: {key: 0 for key in CATEGORY_KEYS} for name in PROVINCE_REGION}
        region_counts = {name: {key: 0 for key in CATEGORY_KEYS} for name in REGION_ORDER}
        for code, values in counts.items():
            municipality = municipality_by_id[code]
            add_counts(region_counts[municipality["region"]], values)
            province = municipality.get("province")
            if province and municipality["region"] != "Brussel":
                add_counts(province_counts[province], values)
            municipality_series[code].append(attainment_point(year, values))

        province_match = source_municipality_counts == source_provinces
        if not province_match:
            raise RuntimeError(f"{year}: original source province totals do not reconcile")
        for province, values in province_counts.items():
            province_series[province].append(attainment_point(year, values))

        region_match = True
        for region, values in region_counts.items():
            if values != source_regions[region]:
                region_match = False
                raise RuntimeError(f"{year}: region total mismatch for {region}: {values} != {source_regions[region]}")
            region_series[region].append(attainment_point(year, values))

        combined = {key: 0 for key in CATEGORY_KEYS}
        for values in counts.values():
            add_counts(combined, values)
        if combined != source_belgium:
            raise RuntimeError(f"{year}: Belgium total mismatch: {combined} != {source_belgium}")
        belgium_series.append(attainment_point(year, combined))
        validation.append({
            "year": year,
            "sourceMunicipalityCount": 581,
            "currentMunicipalityCount": len(counts),
            "provinceTotalsMatchAfterCrossProvinceAdjustment": province_match,
            "regionTotalsMatch": region_match,
            "belgiumTotalMatches": True,
        })
        print(f"{year}: 581 source municipalities → 565 current municipalities; original province, current region and Belgium totals reconcile")

    regional_data = {}
    early_workbook = download_workbook(SOURCES["earlySchoolLeavers"])
    regional_data["earlySchoolLeavers"] = parse_lfs_region_sheet(
        early_workbook,
        "ESl_reg",
        "ESL_sex",
        [2004, 2005, 2014, 2017, 2021],
        "18–24 jaar",
        "Percentage 18- tot 24-jarigen zonder diploma hoger secundair onderwijs die geen onderwijs of opleiding meer volgen.",
        SOURCES["earlySchoolLeavers"],
    )
    regional_data["earlySchoolLeavers"]["sourcePage"] = "https://statbel.fgov.be/nl/themas/werk-opleiding/opleidingen-en-onderwijs/vroegtijdige-schoolverlaters"

    neet_workbook = download_workbook(SOURCES["neet"])
    regional_data["neet15to29"] = parse_lfs_region_sheet(
        neet_workbook,
        "NEET 15-29_reg",
        "NEET 15-29_sex",
        [2004, 2005, 2017, 2021],
        "15–29 jaar",
        "Percentage 15- tot 29-jarigen dat noch werk heeft, noch onderwijs of opleiding volgt.",
        SOURCES["neet"],
    )
    regional_data["neet15to29"]["sourcePage"] = "https://statbel.fgov.be/nl/themas/werk-opleiding/opleidingen-en-onderwijs/neet"

    lifelong_workbook = download_workbook(SOURCES["lifelongLearning"])
    regional_data["lifelongLearning12Months"] = parse_lifelong_learning(lifelong_workbook)

    output = {
        "metadata": {
            "datasetId": "statbel-education-attainment-and-regional-indicators-2011-2025",
            "publisher": "Statbel (Algemene Directie Statistiek - Statistics Belgium)",
            "license": "Creative Commons Naamsvermelding 4.0 Internationaal (CC BY 4.0)",
            "licenseUrl": "https://creativecommons.org/licenses/by/4.0/",
            "attainmentSourcePage": "https://statbel.fgov.be/nl/themas/werk-opleiding/opleidingen-en-onderwijs/onderwijsniveau",
            "attainmentSourceUrl": SOURCES["attainment"],
            "attainmentYears": ATTAINMENT_YEARS,
            "latestAttainmentYear": 2023,
            "attainmentPopulation": "Bevolking van 25 tot 64 jaar, woonachtig in België op 1 januari van het referentiejaar.",
            "attainmentCategories": {
                "low": "Geen diploma of hoogstens lager secundair onderwijs.",
                "medium": "Hoger secundair onderwijs.",
                "high": "Hoger onderwijs.",
                "unknown": "Onderwijsniveau niet aangegeven.",
            },
            "attainmentDenominator": "Aandelen laag/middelbaar/hoog zijn berekend op de bevolking met een gekend onderwijsniveau. Onbekend wordt afzonderlijk getoond als aandeel van de totale bevolking van 25–64 jaar.",
            "attainmentGeography": "565 Belgische gemeenten, geharmoniseerd naar de REFNIS-indeling 2025. De bronreeksen 2011–2023 gebruiken dezelfde 581 gemeentelijke eenheden; fusies vanaf 2025 zijn opgeteld naar de huidige gemeenten. De fusie Beveren-Kruibeke-Zwijndrecht overschrijdt de provinciegrens: historisch Zwijndrecht (Antwerpen) wordt vanaf de huidige indeling aan Oost-Vlaanderen toegewezen. Provinciale tijdreeksen zijn daarom herberekend volgens de huidige gemeentelijke provincie-indeling; zij worden niet vergeleken met de ongewijzigde historische Statbel-provincietotalen.",
            "attainmentValidation": "Voor alle 13 jaren zijn de 581 bronmunicipaliteiten exact gereconcilieerd met de officiële historische Statbel-provincietotalen, en zijn de 565 geharmoniseerde gemeenten exact gereconcilieerd met de officiële gewest- en Belgische totalen. Provinciale tijdreeksen zijn berekend volgens de huidige 2025-gemeentegrenzen; de provincieoverschrijdende fusie Beveren-Kruibeke-Zwijndrecht is expliciet verwerkt.",
            "regionalIndicators": "De regionale EAK-indicatoren zijn officiële Statbel-percentages. Ontbrekende gewestwaarden worden niet geschat; methodologische breuken zijn expliciet geregistreerd.",
        },
        "attainment": {
            "years": ATTAINMENT_YEARS,
            "municipalities": [
                {
                    "id": code,
                    "name": municipality_by_id[code]["name"],
                    "province": municipality_by_id[code].get("province"),
                    "region": municipality_by_id[code]["region"],
                    "values": municipality_series[code],
                }
                for code in sorted(current_ids)
            ],
            "provinces": [
                {
                    "name": name,
                    "region": PROVINCE_REGION[name],
                    "values": province_series[name],
                }
                for name in sorted(PROVINCE_REGION)
            ],
            "regions": [
                {"name": name, "values": region_series[name]}
                for name in REGION_ORDER
            ],
            "belgium": belgium_series,
            "validation": validation,
        },
        "regionalIndicators": regional_data,
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUTPUT_PATH.relative_to(ROOT)}: 565 municipalities, 13 attainment years, 3 regional indicators.")


if __name__ == "__main__":
    main()
