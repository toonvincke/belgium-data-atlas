#!/usr/bin/env python3
"""Download, harmonise and validate Statbel housing and real-estate datasets."""
from __future__ import annotations

import json
import runpy
import time
import unicodedata
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src/data/generated"
TMP = Path("/tmp/statbel-housing-import")
STOCK_URLS = {
    2023: "https://statbel.fgov.be/sites/default/files/files/opendata/Buildstock/building_stock_open_data_2023.xlsx",
    2024: "https://statbel.fgov.be/sites/default/files/files/opendata/Buildstock/building_stock_open_data_2024.xlsx",
    2025: "https://statbel.fgov.be/sites/default/files/files/opendata/Buildstock/building_stock_open_data_2025.xlsx",
    2026: "https://statbel.fgov.be/sites/default/files/files/opendata/Buildstock/building_stock_open_data_2026.xlsx",
}
PERMITS_ANNUAL_URL = "https://statbel.fgov.be/sites/default/files/files/documents/Bouwen%20%26%20wonen/2.4%20Bouwvergunningen/BV_tabjaar_EN.xlsx"
PERMITS_MONTHLY_URL = "https://statbel.fgov.be/sites/default/files/files/documents/Bouwen%20%26%20wonen/2.4%20Bouwvergunningen/BV_tabmaand_EN.xlsx"
REAL_ESTATE_URL = "https://statbel.fgov.be/sites/default/files/files/opendata/immo/vastgoed_2010_9999.xlsx"
CENSUS_OWNERSHIP_URL = "https://statbel.fgov.be/sites/default/files/files/documents/Census2021/T04_OWS_BE_NL.XLSX"
CENSUS_OCCUPANCY_URL = "https://statbel.fgov.be/sites/default/files/files/documents/Census2021/T04_OCS_BE_NL.XLSX"

GERMAN_COMMUNITY_CODES = {"63001", "63012", "63013", "63023", "63040", "63048", "63061", "63067", "63087"}
STOCK_STAT_TYPES = {"T1", "T3.1", "T3.2", "T3.3", "T3.7.4", "T5", "T6.1", "T7.1", "T8"}
BUILDING_TYPES = ("R1", "R2", "R3", "R4", "R5", "R6")
PERMIT_METRICS = (
    "residentialNewBuildings",
    "residentialNewDwellings",
    "residentialNewApartments",
    "residentialNewOneDwellingBuildings",
    "residentialNewSurfaceArea",
    "residentialRenovations",
    "nonResidentialNewBuildings",
    "nonResidentialNewVolume",
    "nonResidentialRenovations",
)
PERMIT_METRIC_LABELS = {
    "residentialNewBuildings": "Nieuwbouw woongebouwen: aantal gebouwen",
    "residentialNewDwellings": "Nieuwbouw woongebouwen: aantal woongelegenheden",
    "residentialNewApartments": "Nieuwbouw woongebouwen: aantal appartementen",
    "residentialNewOneDwellingBuildings": "Nieuwbouw woongebouwen: gebouwen met één woongelegenheid",
    "residentialNewSurfaceArea": "Nieuwbouw woongebouwen: totale oppervlakte (m²)",
    "residentialRenovations": "Renovatie woongebouwen: aantal gebouwen",
    "nonResidentialNewBuildings": "Nieuwbouw niet-woongebouwen: aantal gebouwen",
    "nonResidentialNewVolume": "Nieuwbouw niet-woongebouwen: volume (m³)",
    "nonResidentialRenovations": "Renovatie niet-woongebouwen: aantal gebouwen",
}
PROPERTY_TYPES = {
    "Alle huizen met 2, 3, 4 of meer gevels (excl. appartementen)": "allHouses",
    "Appartementen": "apartments",
    "Huizen met 2 of 3 gevels (gesloten + halfopen bebouwing)": "attachedHouses",
    "Huizen met 4 of meer gevels (open bebouwing)": "detachedHouses",
}
PROPERTY_TYPE_LABELS = {
    "allHouses": "Alle huizen (exclusief appartementen)",
    "apartments": "Appartementen",
    "attachedHouses": "Gesloten en halfopen bebouwing",
    "detachedHouses": "Open bebouwing",
}
REGION_CODES = {
    "vlaanderen": "02000",
    "wallonie": "03000",
    "brussels hoofdstedelijk gewest": "04000",
    "brussel": "04000",
}

def download(url: str, filename: str) -> Path:
    TMP.mkdir(parents=True, exist_ok=True)
    path = TMP / filename
    request = urllib.request.Request(url, headers={"User-Agent": "Belgium-Data-Atlas-Statbel-Importer/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response, path.open("wb") as output:
        output.write(response.read())
    if path.stat().st_size < 1000:
        raise RuntimeError(f"Unexpectedly small Statbel download: {filename} ({path.stat().st_size} bytes)")
    return path

def clean_text(value: Any) -> str:
    return str(value).strip() if value is not None else ""

def normalise(value: Any) -> str:
    text = unicodedata.normalize("NFKD", clean_text(value)).encode("ascii", "ignore").decode("ascii").lower()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in text).split())

def normalise_province(value: Any) -> str:
    text = normalise(value)
    for prefix in ("provincie ", "province ", "prov "):
        if text.startswith(prefix):
            text = text[len(prefix):]
    return text

def as_code(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, (int, float)) and float(value).is_integer():
        return str(int(value)).zfill(5)
    code = clean_text(value)
    if code.endswith(".0"):
        code = code[:-2]
    return code.zfill(5) if code.isdigit() else None

def as_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return int(value)
    text = clean_text(value).replace(".", "").replace(",", ".")
    try:
        return int(float(text))
    except ValueError:
        return None

def as_number(value: Any) -> int | float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        text = clean_text(value).replace(".", "").replace(",", ".")
        try:
            number = float(text)
        except ValueError:
            return None
    return int(number) if number.is_integer() else number

def find_header(ws, required: set[str], max_rows: int = 20):
    for row_index, row in enumerate(ws.iter_rows(min_row=1, max_row=max_rows, values_only=True), start=1):
        headers = [clean_text(value) for value in row]
        lowered = {header.lower() for header in headers}
        if required.issubset(lowered):
            return row_index, headers
    raise RuntimeError(f"Could not find header {sorted(required)} in sheet {ws.title}")

def row_value(row, headers, name):
    index = next((i for i, header in enumerate(headers) if header.lower() == name.lower()), None)
    return row[index] if index is not None and len(row) > index else None

def load_reference():
    namespace = runpy.run_path(str(ROOT / "scripts/ingest_statbel_population.py"))
    municipalities = json.loads((ROOT / "src/data/generated/municipalities.json").read_text(encoding="utf-8"))
    current_ids = {str(item["id"]).zfill(5) for item in municipalities}
    if len(current_ids) != 565:
        raise RuntimeError(f"Expected 565 current municipalities, found {len(current_ids)}")
    if not GERMAN_COMMUNITY_CODES.issubset(current_ids):
        raise RuntimeError("German-speaking Community municipality list does not match the current municipality catalogue")
    return municipalities, current_ids, namespace["MAP_2018_TO_2019"], namespace["MAP_2019_TO_2025"]

def canonical_code(code: str, year: int, map_2018_to_2019, map_2019_to_2025) -> str:
    if year <= 2018:
        code = map_2018_to_2019.get(code, code)
    if year <= 2024:
        code = map_2019_to_2025.get(code, code)
    return code

def build_municipality_geo(municipalities, province_names):
    province_lookup = {normalise_province(name): code for code, name in province_names.items()}
    result = {}
    for municipality in municipalities:
        code = str(municipality["id"]).zfill(5)
        region_name = normalise(municipality.get("region"))
        region_code = REGION_CODES.get(region_name)
        province_name = normalise_province(municipality.get("province"))
        province_code = province_lookup.get(province_name)
        if region_code is None:
            raise RuntimeError(f"Unknown region for municipality {code}: {municipality.get('region')}")
        if region_code != "04000" and province_code is None:
            raise RuntimeError(f"Could not resolve province code for municipality {code}: {municipality.get('province')}")
        result[code] = {
            "name": municipality["name"],
            "province": municipality.get("province"),
            "provinceCode": province_code,
            "region": municipality.get("region"),
            "regionCode": region_code,
        }
    return result

def write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)} ({path.stat().st_size:,} bytes)")

def sum_values(values):
    return sum(value for value in values if isinstance(value, (int, float)))

def aggregate_community(geographies, years, value_getter):
    result = {}
    for year in years:
        result[str(year)] = value_getter(GERMAN_COMMUNITY_CODES, year)
    return result

def parse_building_stock(municipalities, current_ids):
    geographies = {}
    stat_labels = {}
    building_labels = {}
    province_names = {}
    years_present = []
    for year, url in STOCK_URLS.items():
        path = download(url, f"building-stock-{year}.xlsx")
        wb = load_workbook(path, read_only=True, data_only=True)
        ws = wb[str(year)] if str(year) in wb.sheetnames else wb.worksheets[0]
        header_row, headers = find_header(ws, {"cd_year", "cd_refnis", "cd_refnis_lvl", "cd_stat_type", "cd_building_type", "ms_value"})
        index = {name.lower(): i for i, name in enumerate(headers)}
        required = ("cd_year", "cd_refnis", "cd_refnis_nl", "cd_refnis_lvl", "cd_stat_type", "cd_stat_type_nl", "cd_building_type", "cd_building_type_nl", "ms_value")
        if not all(name in index for name in required):
            raise RuntimeError(f"Building-stock columns changed in {year}: {headers}")
        municipality_codes = set()
        sums = defaultdict(int)
        belgium = {}
        for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
            raw_year = row[index["cd_year"]] if len(row) > index["cd_year"] else None
            if raw_year is None:
                break
            row_year = as_int(raw_year)
            if row_year != year:
                continue
            code = as_code(row[index["cd_refnis"]])
            level = as_int(row[index["cd_refnis_lvl"]])
            stat_type = clean_text(row[index["cd_stat_type"]])
            building_type = clean_text(row[index["cd_building_type"]])
            value = as_int(row[index["ms_value"]])
            name = clean_text(row[index["cd_refnis_nl"]])
            stat_label = clean_text(row[index["cd_stat_type_nl"]])
            building_label = clean_text(row[index["cd_building_type_nl"]])
            if not code or level not in (1, 2, 3, 5) or stat_type not in STOCK_STAT_TYPES or building_type not in BUILDING_TYPES:
                continue
            if stat_label:
                stat_labels[stat_type] = stat_label
            if building_label:
                building_labels[building_type] = building_label
            if level == 5:
                if code not in current_ids:
                    raise RuntimeError(f"Unexpected non-current municipality code {code} in building stock {year}")
                municipality_codes.add(code)
                name = next((m["name"] for m in municipalities if str(m["id"]).zfill(5) == code), name)
                sums[(stat_type, building_type)] += value or 0
            elif level == 1 and code == "01000":
                belgium[(stat_type, building_type)] = value
            elif level == 3:
                province_names[code] = name
            geo = geographies.setdefault(code, {"level": level, "name": name, "years": {}})
            geo["years"].setdefault(str(year), {}).setdefault(stat_type, {})[building_type] = value
        wb.close()
        if municipality_codes != current_ids:
            missing = sorted(current_ids - municipality_codes)
            extra = sorted(municipality_codes - current_ids)
            raise RuntimeError(f"Building stock {year}: municipality coverage mismatch; missing={missing[:10]}, extra={extra[:10]}")
        for key, municipal_sum in sums.items():
            official = belgium.get(key)
            if official is None:
                if municipal_sum != 0:
                    raise RuntimeError(f"Building stock {year} has municipal values but no Belgium aggregate for {key}: {municipal_sum}")
                continue
            if municipal_sum != official:
                raise RuntimeError(f"Building stock {year} reconciliation failed for {key}: municipalities={municipal_sum}, Belgium={official}")
        years_present.append(year)
        print(f"Building stock {year}: {len(municipality_codes)} municipalities; {len(sums)} reconciled measures")
    municipality_geo = build_municipality_geo(municipalities, province_names)
    community = {}
    for year in years_present:
        year_values = {}
        for stat_type in STOCK_STAT_TYPES:
            year_values[stat_type] = {}
            for building_type in BUILDING_TYPES:
                year_values[stat_type][building_type] = sum(
                    geographies[code]["years"][str(year)].get(stat_type, {}).get(building_type) or 0
                    for code in GERMAN_COMMUNITY_CODES
                )
        community[str(year)] = year_values
    payload = {
        "metadata": {
            "title": "Statbel cadastral building stock",
            "sourceUrls": list(STOCK_URLS.values()),
            "referenceYears": years_present,
            "geographicLevels": ["municipality", "province", "region", "Belgium"],
            "license": "Statbel Open Data",
            "retrievedAt": time.strftime("%Y-%m-%d", time.gmtime()),
            "communityAggregation": "Duitstalige Gemeenschap: som van de negen gemeenten; uitsluitend voor optelbare aantallen.",
        },
        "years": years_present,
        "statTypes": stat_labels,
        "buildingTypes": building_labels,
        "municipalityGeo": municipality_geo,
        "geographies": geographies,
        "communities": {
            "germanSpeaking": {
                "name": "Duitstalige Gemeenschap",
                "level": "community",
                "years": community,
            }
        },
    }
    return payload, municipality_geo

def permit_rows(ws):
    header_row, headers = find_header(ws, {"refnis", "year"})
    lower = [header.lower() for header in headers]
    code_col = lower.index("refnis")
    year_col = lower.index("year")
    month_col = lower.index("month") if "month" in lower else None
    first_metric = 4 if month_col is not None else 3
    metric_cols = list(range(first_metric, len(headers) - 1))
    if len(metric_cols) != len(PERMIT_METRICS):
        raise RuntimeError(f"Unexpected building-permit metric columns in {ws.title}: {headers}")
    yield headers, code_col, year_col, month_col, metric_cols, header_row
    for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
        if row[code_col] is None:
            break
        yield row

def parse_permits(municipalities, current_ids, municipality_geo):
    province_code_by_name = {
        normalise_province(value["province"]): value["provinceCode"]
        for value in municipality_geo.values() if value.get("provinceCode")
    }
    annual_path = download(PERMITS_ANNUAL_URL, "building-permits-annual.xlsx")
    monthly_path = download(PERMITS_MONTHLY_URL, "building-permits-monthly.xlsx")
    annual_wb = load_workbook(annual_path, read_only=True, data_only=True)
    monthly_wb = load_workbook(monthly_path, read_only=True, data_only=True)
    annual = {}
    annual_municipality_codes = defaultdict(set)
    annual_sums = defaultdict(int)
    annual_missing = defaultdict(int)
    annual_belgium = {}
    for sheet_name, level in (("Belgium", 1), ("Regions", 2), ("Provinces", 3), ("Municipalities", 5)):
        if sheet_name not in annual_wb.sheetnames:
            raise RuntimeError(f"Missing {sheet_name} sheet in annual permits workbook")
        ws = annual_wb[sheet_name]
        iterator = permit_rows(ws)
        first = next(iterator)
        headers, code_col, year_col, month_col, metric_cols, header_row = first
        lower_headers = [header.lower() for header in headers]
        place_col = lower_headers.index("place") if "place" in lower_headers else None
        for row in iterator:
            code = as_code(row[code_col] if len(row) > code_col else None)
            year = as_int(row[year_col] if len(row) > year_col else None)
            if not code or year is None:
                continue
            if level == 3 and place_col is not None:
                mapped_province = province_code_by_name.get(normalise_province(row[place_col]))
                if mapped_province:
                    code = mapped_province
            metrics = {metric: as_number(row[col] if len(row) > col else None) for metric, col in zip(PERMIT_METRICS, metric_cols)}
            annual.setdefault(code, {})[str(year)] = metrics
            if level == 5:
                if code not in current_ids:
                    raise RuntimeError(f"Unexpected municipality code {code} in annual permits {year}")
                annual_municipality_codes[year].add(code)
                for metric in PERMIT_METRICS:
                    if metrics[metric] is None:
                        annual_missing[(year, metric)] += 1
                    else:
                        annual_sums[(year, metric)] += metrics[metric]
            elif level == 1 and code == "01000":
                annual_belgium[year] = metrics
    annual_wb.close()
    annual_years = sorted(annual_municipality_codes)
    if annual_years != list(range(1996, 2026)):
        raise RuntimeError(f"Unexpected annual permit years: {annual_years}")
    annual_reconciliation = {}
    province_codes = sorted({value["provinceCode"] for value in municipality_geo.values() if value.get("provinceCode")})
    for year in annual_years:
        if annual_municipality_codes[year] != current_ids:
            raise RuntimeError(f"Annual permits {year} do not cover all 565 current municipalities")
        annual_reconciliation[str(year)] = {}
        for metric in PERMIT_METRICS:
            municipal_sum = annual_sums[(year, metric)]
            missing = annual_missing[(year, metric)]
            official = annual_belgium.get(year, {}).get(metric)
            tolerance = 5
            if official is None:
                raise RuntimeError(f"Missing Belgium annual permit aggregate for {year} {metric}")
            municipal_difference = official - municipal_sum
            if missing == 0 and abs(municipal_difference) > tolerance:
                print(f"Source note: annual municipal sum differs from Belgium for {year} {metric} by {municipal_difference}; published aggregates are retained separately.")
            region_values = [annual.get(code, {}).get(str(year), {}).get(metric) for code in ("02000", "03000", "04000")]
            region_difference = None
            if all(value is not None for value in region_values):
                region_difference = official - sum(region_values)
                if abs(region_difference) > tolerance:
                    raise RuntimeError(f"Annual permit regional aggregates do not reconcile for {year} {metric}: {region_difference}")
            province_values = [annual.get(code, {}).get(str(year), {}).get(metric) for code in province_codes]
            brussels_value = annual.get("04000", {}).get(str(year), {}).get(metric)
            province_difference = None
            if all(value is not None for value in province_values) and brussels_value is not None:
                province_difference = official - sum(province_values) - brussels_value
                if abs(province_difference) > tolerance:
                    raise RuntimeError(f"Annual permit provincial aggregates do not reconcile for {year} {metric}: {province_difference}")
            annual_reconciliation[str(year)][metric] = {
                "municipalityMissingValues": missing,
                "municipalityPublishedSum": municipal_sum,
                "belgiumTotal": official,
                "municipalityDifference": municipal_difference,
                "regionDifference": region_difference,
                "provincePlusBrusselsDifference": province_difference,
            }
    monthly = {}
    monthly_codes = defaultdict(set)
    monthly_sums = defaultdict(int)
    monthly_missing = defaultdict(int)
    monthly_belgium = {}
    for sheet_name, level in (("Belgium", 1), ("Regions", 2), ("Provinces", 3), ("Municipalities", 5)):
        if sheet_name not in monthly_wb.sheetnames:
            raise RuntimeError(f"Missing {sheet_name} sheet in monthly permits workbook")
        ws = monthly_wb[sheet_name]
        iterator = permit_rows(ws)
        first = next(iterator)
        headers, code_col, year_col, month_col, metric_cols, header_row = first
        if month_col is None:
            raise RuntimeError("Monthly building-permit sheet has no Month column")
        lower_headers = [header.lower() for header in headers]
        place_col = lower_headers.index("place") if "place" in lower_headers else None
        for row in iterator:
            code = as_code(row[code_col] if len(row) > code_col else None)
            year = as_int(row[year_col] if len(row) > year_col else None)
            month = as_int(row[month_col] if len(row) > month_col else None)
            if not code or year != 2026 or month is None:
                continue
            if level == 3 and place_col is not None:
                mapped_province = province_code_by_name.get(normalise_province(row[place_col]))
                if mapped_province:
                    code = mapped_province
            metrics = {metric: as_number(row[col] if len(row) > col else None) for metric, col in zip(PERMIT_METRICS, metric_cols)}
            if level == 5:
                if code not in current_ids:
                    raise RuntimeError(f"Unexpected municipality code {code} in monthly permits 2026")
                monthly.setdefault(code, {})[str(month)] = metrics
                monthly_codes[month].add(code)
                for metric in PERMIT_METRICS:
                    if metrics[metric] is None:
                        monthly_missing[(month, metric)] += 1
                    else:
                        monthly_sums[(month, metric)] += metrics[metric]
            elif level == 1 and code == "01000":
                monthly_belgium[month] = metrics
                monthly.setdefault(code, {})[str(month)] = metrics
            else:
                monthly.setdefault(code, {})[str(month)] = metrics
    monthly_wb.close()
    available_months = sorted(monthly_codes)
    if not available_months:
        raise RuntimeError("No 2026 monthly building-permit data found")
    monthly_reconciliation = {}
    for month in available_months:
        if monthly_codes[month] != current_ids:
            raise RuntimeError(f"Monthly permits 2026-{month:02d} do not cover all 565 municipalities")
        monthly_reconciliation[str(month)] = {}
        for metric in PERMIT_METRICS:
            municipal_sum = monthly_sums[(month, metric)]
            missing = monthly_missing[(month, metric)]
            official = monthly_belgium.get(month, {}).get(metric)
            tolerance = 5
            if official is None:
                raise RuntimeError(f"Missing Belgium monthly permit aggregate for 2026-{month:02d} {metric}")
            municipal_difference = official - municipal_sum
            if missing == 0 and abs(municipal_difference) > tolerance:
                print(f"Source note: monthly municipal sum differs from Belgium for 2026-{month:02d} {metric} by {municipal_difference}; published aggregates are retained separately.")
            region_values = [monthly.get(code, {}).get(str(month), {}).get(metric) for code in ("02000", "03000", "04000")]
            region_difference = None
            if all(value is not None for value in region_values):
                region_difference = official - sum(region_values)
                if abs(region_difference) > tolerance:
                    raise RuntimeError(f"Monthly permit regional aggregates do not reconcile for 2026-{month:02d} {metric}: {region_difference}")
            province_values = [monthly.get(code, {}).get(str(month), {}).get(metric) for code in province_codes]
            brussels_value = monthly.get("04000", {}).get(str(month), {}).get(metric)
            province_difference = None
            if all(value is not None for value in province_values) and brussels_value is not None:
                province_difference = official - sum(province_values) - brussels_value
                if abs(province_difference) > tolerance:
                    raise RuntimeError(f"Monthly permit provincial aggregates do not reconcile for 2026-{month:02d} {metric}: {province_difference}")
            monthly_reconciliation[str(month)][metric] = {
                "municipalityMissingValues": missing,
                "municipalityPublishedSum": municipal_sum,
                "belgiumTotal": official,
                "municipalityDifference": municipal_difference,
                "regionDifference": region_difference,
                "provincePlusBrusselsDifference": province_difference,
            }
    community_annual = {}
    for year in annual_years:
        community_annual[str(year)] = {}
        for metric in PERMIT_METRICS:
            values = [annual[code][str(year)].get(metric) for code in GERMAN_COMMUNITY_CODES]
            community_annual[str(year)][metric] = sum(values) if all(value is not None for value in values) else None
    community_monthly = {}
    for month in available_months:
        community_monthly[str(month)] = {}
        for metric in PERMIT_METRICS:
            values = [monthly[code][str(month)].get(metric) for code in GERMAN_COMMUNITY_CODES]
            community_monthly[str(month)][metric] = sum(values) if all(value is not None for value in values) else None
    ytd = {}
    for code, month_data in monthly.items():
        totals = {}
        for metric in PERMIT_METRICS:
            values = [month_data.get(str(month), {}).get(metric) for month in available_months]
            totals[metric] = sum(values) if all(value is not None for value in values) else None
        ytd[code] = totals
    for month in available_months:
        for code in current_ids:
            if str(month) not in monthly.get(code, {}):
                raise RuntimeError(f"Missing monthly permit data for municipality {code}, month {month}")
    print(f"Building permits: {len(annual_years)} annual years; 2026 months {available_months[0]}–{available_months[-1]}")
    return {
        "metadata": {
            "title": "Statbel building permits",
            "annualSourceUrl": PERMITS_ANNUAL_URL,
            "monthlySourceUrl": PERMITS_MONTHLY_URL,
            "annualYears": annual_years,
            "monthly2026Months": available_months,
            "annualReconciliation": annual_reconciliation,
            "monthly2026Reconciliation": monthly_reconciliation,
            "municipalityReconciliationNote": "Municipal-level values are preserved as published. In some periods their sum differs from the direct Belgium total; official province, region and Belgium aggregates are retained separately and are never recalculated from municipalities.",
            "license": "Statbel Open Data",
            "retrievedAt": time.strftime("%Y-%m-%d", time.gmtime()),
        },
        "metricLabels": PERMIT_METRIC_LABELS,
        "annual": annual,
        "communities": {
            "germanSpeaking": {
                "name": "Duitstalige Gemeenschap",
                "annual": community_annual,
            }
        },
        "monthly2026": {
            "year": 2026,
            "months": available_months,
            "throughMonth": max(available_months),
            "geographies": {
                code: {
                    "months": monthly.get(code, {}),
                    "ytd": ytd.get(code, {}),
                } for code in sorted(set(monthly) | {"01000", "02000", "03000", "04000"})
            },
            "communities": {
                "germanSpeaking": {
                    "name": "Duitstalige Gemeenschap",
                    "months": community_monthly,
                    "ytd": {
                        metric: (
                            sum(community_monthly[str(month)][metric] for month in available_months)
                            if all(community_monthly[str(month)][metric] is not None for month in available_months)
                            else None
                        )
                        for metric in PERMIT_METRICS
                    },
                }
            },
        },
    }

def parse_real_estate(municipalities, current_ids, municipality_geo):
    province_code_by_name = {
        normalise_province(value["province"]): value["provinceCode"]
        for value in municipality_geo.values() if value.get("provinceCode")
    }
    path = download(REAL_ESTATE_URL, "real-estate-sales.xlsx")
    wb = load_workbook(path, read_only=True, data_only=True)
    annual = {}
    quarter_data = defaultdict(dict)
    annual_codes = defaultdict(set)
    annual_sums = defaultdict(int)
    annual_belgium = {}
    quarter_codes = defaultdict(set)
    quarter_sums = defaultdict(int)
    quarter_belgium = {}
    geography_meta = {}
    for ws in wb.worksheets:
        header_row, headers = find_header(ws, {"cd_year", "cd_refnis", "cd_niveau_refnis", "cd_type_nl", "cd_period", "cd_class_surface", "ms_total_transactions", "ms_p_50_median"})
        idx = {header.lower(): i for i, header in enumerate(headers)}
        for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
            if row[idx["cd_year"]] is None:
                break
            year = as_int(row[idx["cd_year"]])
            code = as_code(row[idx["cd_refnis"]])
            level = as_int(row[idx["cd_niveau_refnis"]])
            if year is None or not code or level not in (1, 2, 3, 5):
                continue
            surface = normalise(row[idx["cd_class_surface"]])
            if "total" not in surface and "totaal" not in surface:
                continue
            property_label = clean_text(row[idx["cd_type_nl"]])
            property_type = PROPERTY_TYPES.get(property_label)
            if property_type is None:
                raise RuntimeError(f"Unknown real-estate property type: {property_label}")
            period = clean_text(row[idx["cd_period"]]).upper()
            stats = {
                "transactions": as_int(row[idx["ms_total_transactions"]]),
                "p25": as_number(row[idx["ms_p_25"]]) if "ms_p_25" in idx else None,
                "median": as_number(row[idx["ms_p_50_median"]]),
                "p75": as_number(row[idx["ms_p_75"]]) if "ms_p_75" in idx else None,
            }
            name = clean_text(row[idx["cd_refnis_nl"]]) if "cd_refnis_nl" in idx else code
            if level == 3:
                code = province_code_by_name.get(normalise_province(name), code)
            geography_meta[code] = {"level": level, "name": name}
            if level == 5 and code not in current_ids:
                raise RuntimeError(f"Unexpected municipality code {code} in real-estate dataset")
            if period == "Y":
                annual.setdefault(code, {}).setdefault(property_type, {})[str(year)] = stats
                if level == 5:
                    annual_codes[(year, property_type)].add(code)
                    annual_sums[(year, property_type)] += stats["transactions"] or 0
                elif level == 1 and code == "01000":
                    annual_belgium[(year, property_type)] = stats["transactions"]
            elif period.startswith("Q") and period[1:].isdigit():
                key = (year, int(period[1:]))
                quarter_data[key].setdefault(code, {})[property_type] = stats
                if level == 5:
                    quarter_codes[(year, period, property_type)].add(code)
                    quarter_sums[(year, period, property_type)] += stats["transactions"] or 0
                elif level == 1 and code == "01000":
                    quarter_belgium[(year, period, property_type)] = stats["transactions"]
    wb.close()
    years = sorted({int(year) for geo in annual.values() for prop in geo.values() for year in prop})
    if not years:
        raise RuntimeError("No annual real-estate price data found")
    for (year, property_type), codes in annual_codes.items():
        if codes != current_ids:
            raise RuntimeError(f"Real-estate annual {year} {property_type}: expected 565 municipalities, found {len(codes)}")
        municipal_sum = annual_sums[(year, property_type)]
        official = annual_belgium.get((year, property_type))
        if official is None or municipal_sum != official:
            raise RuntimeError(f"Real-estate annual transaction reconciliation failed: {year} {property_type} {municipal_sum} != {official}")
    if not quarter_data:
        raise RuntimeError("No quarterly real-estate data found")
    latest_quarter_key = max(quarter_data)
    latest_quarter_geographies = quarter_data[latest_quarter_key]
    latest_year, latest_q = latest_quarter_key
    latest_period = f"Q{latest_q}"
    for property_type in PROPERTY_TYPES.values():
        codes = quarter_codes[(latest_year, latest_period, property_type)]
        if codes != current_ids:
            raise RuntimeError(f"Real-estate {latest_year} {latest_period} {property_type}: expected 565 municipalities, found {len(codes)}")
        municipal_sum = quarter_sums[(latest_year, latest_period, property_type)]
        official = quarter_belgium.get((latest_year, latest_period, property_type))
        if official is None or municipal_sum != official:
            raise RuntimeError(f"Real-estate quarterly transaction reconciliation failed: {latest_year} {latest_period} {property_type} {municipal_sum} != {official}")
    print(f"Real estate: annual {min(years)}–{max(years)}; latest quarter {latest_year} {latest_period}")
    return {
        "metadata": {
            "title": "Statbel real-estate transactions and prices",
            "sourceUrl": REAL_ESTATE_URL,
            "annualYears": years,
            "latestQuarter": {"year": latest_year, "period": latest_period},
            "geographicLevels": ["municipality", "province", "region", "Belgium"],
            "medianSuppressionThreshold": 16,
            "license": "Statbel Open Data",
            "retrievedAt": time.strftime("%Y-%m-%d", time.gmtime()),
            "methodologyNote": "Median and percentile prices are not published when fewer than 16 valid transactions are available for an aggregate. Missing values are preserved as null.",
        },
        "propertyTypes": PROPERTY_TYPE_LABELS,
        "annual": annual,
        "latestQuarter": {
            "year": latest_year,
            "period": latest_period,
            "geographies": latest_quarter_geographies,
        },
    }

def classify_census_geo(code, label, province_code_by_name, province_codes, current_ids, year, map_2018_to_2019, map_2019_to_2025):
    if code == "01000":
        return "belgium", code
    if code in {"02000", "03000", "04000"}:
        return "region", code
    label_norm = normalise(label)
    if "duitstalige gemeenschap" in label_norm or "communaute germanophone" in label_norm:
        return "community", "germanSpeaking"
    if "vlaamse gemeenschap" in label_norm or "communaute flamande" in label_norm:
        return "community", "flemish"
    if "franse gemeenschap" in label_norm or "communaute francaise" in label_norm:
        return "community", "french"
    province_name_code = province_code_by_name.get(normalise_province(label))
    if province_name_code:
        return "province", province_name_code
    if code in province_codes:
        return "province", code
    community_codes = {"03001": "germanSpeaking", "20001": "flemish", "20002": "french"}
    if code in community_codes:
        return "community", community_codes[code]
    if len(code) == 5 and not code.endswith("000"):
        mapped = canonical_code(code, year, map_2018_to_2019, map_2019_to_2025)
        if mapped in current_ids:
            return "municipality", mapped
    if "provincie" in normalise(label) or "province" in normalise(label):
        return "province", code
    return None, None

def parse_census_workbook(path, table_type, municipalities, current_ids, map_2018_to_2019, map_2019_to_2025, province_code_by_name, province_codes):
    wb = load_workbook(path, read_only=True, data_only=True)
    geographies = {}
    communities = {}
    category_labels = {}
    for ws in wb.worksheets:
        if not ws.title.startswith("CENSUS_"):
            continue
        year = 2011 if "2011" in ws.title or "_11_" in ws.title else 2021
        header_row, headers = find_header(ws, {"code-nis"})
        lower = [header.lower() for header in headers]
        code_col = lower.index("code-nis")
        label_col = next(
            (i for i, header in enumerate(lower) if header in {"verblijfplaats", "geografische eenheid", "geografische indeling"}),
            code_col + 1,
        )
        label_row = next(ws.iter_rows(min_row=header_row - 1, max_row=header_row - 1, values_only=True))
        measure_headers = [clean_text(value) for value in label_row]
        total_col = next(
            (i for i, header in enumerate(measure_headers) if normalise(header) in {"totaal", "total"}),
            None,
        )
        if total_col is None:
            raise RuntimeError(f"No total column in Census measure header row {header_row - 1} of {ws.title}: {measure_headers}")
        category_cols = [
            i for i in range(max(code_col, label_col) + 1, total_col)
            if i < len(measure_headers) and measure_headers[i]
        ]
        category_labels = {measure_headers[i]: measure_headers[i] for i in category_cols}
        category_values = defaultdict(lambda: defaultdict(int))
        municipality_codes = set()
        belgium_values = {}
        direct_communities = {}
        for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
            code = as_code(row[code_col] if len(row) > code_col else None)
            if not code:
                break
            label = clean_text(row[label_col] if len(row) > label_col else "")
            values = {measure_headers[i]: as_int(row[i] if len(row) > i else None) for i in category_cols}
            total = as_int(row[total_col] if len(row) > total_col else None)
            level, key = classify_census_geo(code, label, province_code_by_name, province_codes, current_ids, year, map_2018_to_2019, map_2019_to_2025)
            if level is None:
                continue
            if level == "municipality":
                municipality_codes.add(key)
                for category, value in values.items():
                    if value is not None:
                        category_values[key][category] += value
                if total is not None:
                    category_values[key]["__total__"] += total
            elif level == "community":
                direct_communities[key] = {"name": label, "categories": values, "total": total}
            else:
                geo = geographies.setdefault(key, {"level": level, "name": label, "years": {}})
                geo["years"].setdefault(str(year), {})[table_type] = {"categories": values, "total": total}
                if level == "belgium":
                    belgium_values = {**values, "__total__": total}
        if municipality_codes != current_ids:
            raise RuntimeError(f"Census {ws.title} municipality coverage mismatch: {len(municipality_codes)} != 565")
        for category in list(category_labels) + ["__total__"]:
            municipal_sum = sum(category_values[code].get(category, 0) for code in current_ids)
            official = belgium_values.get(category)
            if official is None or municipal_sum != official:
                raise RuntimeError(f"Census {ws.title} {category} reconciliation failed: {municipal_sum} != {official}")
        for code in current_ids:
            geo = geographies.setdefault(code, {"level": "municipality", "name": next(m["name"] for m in municipalities if str(m["id"]).zfill(5) == code), "years": {}})
            record = geo["years"].setdefault(str(year), {}).setdefault(table_type, {"categories": {}, "total": None})
            record["categories"] = {category: category_values[code].get(category) for category in category_labels}
            record["total"] = category_values[code].get("__total__")
        for community_key, value in direct_communities.items():
            communities.setdefault(community_key, {"name": value["name"], "years": {}})
            communities[community_key]["years"].setdefault(str(year), {})[table_type] = {
                "categories": value["categories"],
                "total": value["total"],
            }
    wb.close()
    return geographies, communities

def parse_census(municipalities, current_ids, map_2018_to_2019, map_2019_to_2025, municipality_geo):
    ownership_path = download(CENSUS_OWNERSHIP_URL, "census-ownership.xlsx")
    occupancy_path = download(CENSUS_OCCUPANCY_URL, "census-occupancy.xlsx")
    province_code_by_name = {
        normalise_province(value["province"]): value["provinceCode"]
        for value in municipality_geo.values() if value.get("provinceCode")
    }
    province_codes = {value["provinceCode"] for value in municipality_geo.values() if value["provinceCode"]}
    tenure_geos, tenure_communities = parse_census_workbook(
        ownership_path, "tenure", municipalities, current_ids, map_2018_to_2019, map_2019_to_2025, province_code_by_name, province_codes
    )
    occupancy_geos, occupancy_communities = parse_census_workbook(
        occupancy_path, "occupancy", municipalities, current_ids, map_2018_to_2019, map_2019_to_2025, province_code_by_name, province_codes
    )
    geographies = tenure_geos
    for code, geo in occupancy_geos.items():
        target = geographies.setdefault(code, {"level": geo["level"], "name": geo["name"], "years": {}})
        for year, year_data in geo["years"].items():
            target["years"].setdefault(year, {}).update(year_data)
    communities = tenure_communities
    for community, value in occupancy_communities.items():
        communities.setdefault(community, {"name": value["name"], "years": {}})
        for year, year_data in value["years"].items():
            communities[community]["years"].setdefault(year, {}).update(year_data)
    # Derive the German-speaking Community only for additive Census counts if Statbel does not publish it directly.
    if "germanSpeaking" not in communities:
        communities["germanSpeaking"] = {"name": "Duitstalige Gemeenschap", "years": {}}
    for year in ("2011", "2021"):
        community_year = communities["germanSpeaking"]["years"].setdefault(year, {})
        for table_type in ("tenure", "occupancy"):
            if table_type not in community_year:
                records = [geographies[code]["years"][year][table_type] for code in GERMAN_COMMUNITY_CODES]
                categories = set().union(*(record["categories"].keys() for record in records))
                community_year[table_type] = {
                    "categories": {category: sum(record["categories"].get(category) or 0 for record in records) for category in categories},
                    "total": sum(record["total"] or 0 for record in records),
                }
    print("Census housing: ownership and occupancy, 2011 and 2021; 565 current municipalities")
    return {
        "metadata": {
            "title": "Statbel Census housing characteristics",
            "ownershipSourceUrl": CENSUS_OWNERSHIP_URL,
            "occupancySourceUrl": CENSUS_OCCUPANCY_URL,
            "referenceYears": [2011, 2021],
            "license": "Statbel Open Data",
            "retrievedAt": time.strftime("%Y-%m-%d", time.gmtime()),
            "occupancyNote": "Niet-bewoonde conventionele woningen zijn niet hetzelfde als leegstand; ook tweede verblijven en seizoenswoningen kunnen hieronder vallen.",
            "communityAggregation": "Duitstalige Gemeenschap: directe Statbel-aggregatie indien beschikbaar, anders som van de negen gemeenten. Gemeenschapswaarden worden niet afgeleid uit gewesttotalen.",
        },
        "geographies": geographies,
        "communities": communities,
    }

def main():
    municipalities, current_ids, map_2018_to_2019, map_2019_to_2025 = load_reference()
    stock, municipality_geo = parse_building_stock(municipalities, current_ids)
    permits = parse_permits(municipalities, current_ids, municipality_geo)
    real_estate = parse_real_estate(municipalities, current_ids, municipality_geo)
    census = parse_census(municipalities, current_ids, map_2018_to_2019, map_2019_to_2025, municipality_geo)
    OUT.mkdir(parents=True, exist_ok=True)
    write_json(OUT / "statbel-building-stock-2023-2026.json", stock)
    write_json(OUT / "statbel-building-permits-1996-2026.json", permits)
    write_json(OUT / "statbel-real-estate-2010-2026.json", real_estate)
    write_json(OUT / "statbel-housing-census-2011-2021.json", census)
    print("Statbel housing import completed with all source reconciliations passing.")

if __name__ == "__main__":
    main()
