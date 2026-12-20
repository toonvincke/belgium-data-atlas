#!/usr/bin/env python3
"""Import Statbel road accidents and serious casualties per 100 km of road."""
from __future__ import annotations

import io
import json
from collections import defaultdict
from pathlib import Path
from urllib.request import Request, urlopen

from openpyxl import load_workbook

ACCIDENTS_URL = "https://statbel.fgov.be/sites/default/files/files/documents/mobiliteit/1.1%20Verkeer/1.1.1%20Verkeersongevallen%20en%20-slachtoffers/Accidents_Reg_Prov_100%20km_STATBEL-NL.xlsx"
CASUALTIES_URL = "https://statbel.fgov.be/sites/default/files/files/documents/mobiliteit/1.1%20Verkeer/1.1.1%20Verkeersongevallen%20en%20-slachtoffers/Victim_Acc_Reg_Prov_100%20km_STATBEL-NL.xlsx"
MUNICIPALITIES_PATH = Path(__file__).resolve().parents[1] / "src/data/generated/municipalities.json"
OUTPUT_PATH = Path(__file__).resolve().parents[1] / "src/data/generated/statbel-road-safety.json"
YEARS = tuple(range(2017, 2026))

DETAIL_SHEETS = {
    "2017-2023": tuple(range(2017, 2024)),
    "2024": (2024,),
    "2025": (2025,),
}
REGION_LABELS = {
    "Brussels Hoofdstedelijk Gewest": "Brussel",
    "Vlaams Gewest": "Vlaanderen",
    "Waals Gewest": "Wallonië",
}
PROVINCE_LABELS = {
    "Provincie Antwerpen": "Antwerpen",
    "Provincie West-Vlaanderen": "West-Vlaanderen",
    "Provincie Oost-Vlaanderen": "Oost-Vlaanderen",
    "Provincie Limburg": "Limburg",
    "Provincie Vlaams-Brabant": "Vlaams-Brabant",
    "Provincie Henegouwen": "Henegouwen",
    "Provincie Luik": "Luik",
    "Provincie Luxemburg": "Luxemburg",
    "Provincie Namen": "Namen",
    "Provincie Waals-Brabant": "Waals-Brabant",
    "Brussels Hoofdstedelijk Gewest": "Brussels Hoofdstedelijk Gewest",
}


def download_workbook(url: str):
    request = Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
    with urlopen(request, timeout=120) as response:
        payload = response.read()
    return load_workbook(io.BytesIO(payload), read_only=True, data_only=True)


def code(value) -> str:
    return str(value).strip().zfill(5)


def year_value(value) -> int | None:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def parse_detail_sheet(worksheet, municipality_by_id: dict[str, dict], expected_years: tuple[int, ...]) -> dict[tuple[str, int], dict]:
    header_row = None
    for row_index, row in enumerate(worksheet.iter_rows(values_only=True), start=1):
        if len(row) >= 9 and str(row[0]).strip() == "Gewest" and "REFNIS-code" in str(row[2]):
            header_row = row_index
            break
    if header_row is None:
        raise RuntimeError(f"{worksheet.title}: could not find the municipality data header")

    result = {}
    for row in worksheet.iter_rows(min_row=header_row + 1, values_only=True):
        if len(row) < 9 or row[2] is None or row[4] is None:
            continue
        nis = code(row[2])
        year = year_value(row[4])
        if year not in YEARS:
            continue
        if nis not in municipality_by_id:
            raise RuntimeError(f"{worksheet.title}/{year}: unknown REFNIS code {nis}")
        municipality = municipality_by_id[nis]
        source_name = str(row[3]).strip()
        if not source_name:
            raise RuntimeError(f"{worksheet.title}/{year}: missing municipality name for {nis}")

        count = int(round(float(row[5] or 0)))
        road_km = float(row[6] or 0)
        published_rate = float(row[8] or 0)
        if road_km <= 0 or count < 0:
            raise RuntimeError(f"{worksheet.title}/{year}/{nis}: invalid count or road length")
        calculated_rate = count / road_km * 100
        if abs(calculated_rate - published_rate) > 0.02:
            raise RuntimeError(
                f"{worksheet.title}/{year}/{nis}: rate mismatch {calculated_rate} vs {published_rate}"
            )
        key = (nis, year)
        if key in result:
            raise RuntimeError(f"{worksheet.title}: duplicate municipality/year {key}")
        result[key] = {
            "id": nis,
            "name": municipality["name"],
            "province": municipality.get("province"),
            "region": municipality["region"],
            "year": year,
            "count": count,
            "roadKm": round(road_km, 4),
            "per100Km": round(published_rate, 4),
        }

    expected_ids = set(municipality_by_id)
    for year in expected_years:
        actual_ids = {nis for (nis, record_year) in result if record_year == year}
        if actual_ids != expected_ids:
            missing = sorted(expected_ids - actual_ids)
            extra = sorted(actual_ids - expected_ids)
            raise RuntimeError(
                f"{worksheet.title}/{year}: expected {len(expected_ids)} municipalities; "
                f"found {len(actual_ids)}; missing={missing[:10]}, extra={extra[:10]}"
            )
    return result


def parse_summary(worksheet, group: str) -> dict[tuple[str, int], dict]:
    result = {}
    section = None
    current_geography = None
    for row in worksheet.iter_rows(values_only=True):
        if not row or row[0] is None:
            continue
        label = str(row[0]).strip()
        if label == "Gewesten":
            section = "region"
            current_geography = None
            continue
        if label == "Provincies":
            section = "province"
            current_geography = None
            continue

        if label == "België":
            current_geography = ("belgium", "België")
            continue
        if section == "region" and label in REGION_LABELS:
            current_geography = ("region", REGION_LABELS[label])
            continue
        if section == "province" and label in PROVINCE_LABELS:
            current_geography = ("province", PROVINCE_LABELS[label])
            continue

        year = year_value(row[0])
        if current_geography and year in YEARS and len(row) >= 5:
            key = (f"{current_geography[0]}:{current_geography[1]}", year)
            result[key] = {
                "count": int(round(float(row[1] or 0))),
                "roadKm": round(float(row[2] or 0), 4),
                "per100Km": round(float(row[4] or 0), 4),
            }
    if not result:
        raise RuntimeError(f"{worksheet.title}: could not parse official {group} summary")
    return result


def aggregate(records: list[dict]) -> dict:
    count = sum(item["count"] for item in records)
    road_km = sum(item["roadKm"] for item in records)
    if road_km <= 0:
        raise RuntimeError("Cannot aggregate road-safety data with zero road length")
    return {
        "count": count,
        "roadKm": round(road_km, 4),
        "per100Km": round(count / road_km * 100, 4),
    }


def main() -> None:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_by_id = {code(item["id"]): item for item in municipalities}
    if len(municipality_by_id) != 565:
        raise RuntimeError(f"Expected 565 current municipalities, found {len(municipality_by_id)}")

    accident_book = download_workbook(ACCIDENTS_URL)
    casualty_book = download_workbook(CASUALTIES_URL)
    try:
        accident_detail = {}
        casualty_detail = {}
        for suffix, years in DETAIL_SHEETS.items():
            accident_sheet = "ACC_3_2017_2023" if suffix == "2017-2023" else f"ACC_{4 if suffix == '2024' else 5}_{suffix}"
            casualty_sheet = "VICT_3_2017_2023" if suffix == "2017-2023" else f"VICT_{4 if suffix == '2024' else 5}_{suffix}"
            accident_detail.update(parse_detail_sheet(accident_book[accident_sheet], municipality_by_id, years))
            casualty_detail.update(parse_detail_sheet(casualty_book[casualty_sheet], municipality_by_id, years))

        if set(accident_detail) != set(casualty_detail):
            raise RuntimeError("Accident and casualty files do not cover the same municipality/year keys")

        municipality_records = defaultdict(list)
        for key in sorted(accident_detail):
            accidents = accident_detail[key]
            casualties = casualty_detail[key]
            if abs(accidents["roadKm"] - casualties["roadKm"]) > 0.02:
                raise RuntimeError(f"Road-length denominator mismatch for {key}")
            municipality_records[accidents["id"]].append({
                "year": accidents["year"],
                "accidents": accidents["count"],
                "accidentsPer100Km": accidents["per100Km"],
                "seriousCasualties": casualties["count"],
                "seriousCasualtiesPer100Km": casualties["per100Km"],
                "accidentsRoadKm": accidents["roadKm"],
                "seriousCasualtiesRoadKm": casualties["roadKm"],
            })

        municipalities_output = []
        for nis, source in sorted(municipality_by_id.items()):
            values = municipality_records[nis]
            if [point["year"] for point in values] != list(YEARS):
                raise RuntimeError(f"{source['name']}: incomplete road-safety series")
            municipalities_output.append({
                "id": nis,
                "name": source["name"],
                "province": source.get("province"),
                "region": source["region"],
                "values": values,
            })

        province_output = []
        province_keys = sorted({item.get("province") for item in municipalities if item.get("province")})
        region_output = []
        region_keys = sorted({item["region"] for item in municipalities})
        belgium_output = []

        def build_geography(key_name: str, key_value: str, level: str):
            result = []
            for year in YEARS:
                selected = [
                    point
                    for municipality in municipalities_output
                    if municipality.get(key_name) == key_value
                    for point in municipality["values"]
                    if point["year"] == year
                ]
                combined = aggregate([
                    {"count": p["accidents"], "roadKm": p["accidentsRoadKm"]}
                    for p in selected
                ])
                casualty = aggregate([
                    {"count": p["seriousCasualties"], "roadKm": p["seriousCasualtiesRoadKm"]}
                    for p in selected
                ])
                result.append({
                    "year": year,
                    "accidents": combined["count"],
                    "accidentsRoadKm": combined["roadKm"],
                    "accidentsPer100Km": combined["per100Km"],
                    "seriousCasualties": casualty["count"],
                    "seriousCasualtiesRoadKm": casualty["roadKm"],
                    "seriousCasualtiesPer100Km": casualty["per100Km"],
                })
            return result

        for province in province_keys:
            province_output.append({
                "name": province,
                "region": next(item["region"] for item in municipalities if item.get("province") == province),
                "values": build_geography("province", province, "province"),
            })
        for region in region_keys:
            region_output.append({
                "name": region,
                "values": build_geography("region", region, "region"),
            })
        belgium_output = []
        for year in YEARS:
            selected = [point for municipality in municipalities_output for point in municipality["values"] if point["year"] == year]
            combined = aggregate([{"count": p["accidents"], "roadKm": p["accidentsRoadKm"]} for p in selected])
            casualty = aggregate([{"count": p["seriousCasualties"], "roadKm": p["seriousCasualtiesRoadKm"]} for p in selected])
            belgium_output.append({
                "year": year,
                "accidents": combined["count"],
                "accidentsRoadKm": combined["roadKm"],
                "accidentsPer100Km": combined["per100Km"],
                "seriousCasualties": casualty["count"],
                "seriousCasualtiesRoadKm": casualty["roadKm"],
                "seriousCasualtiesPer100Km": casualty["per100Km"],
            })

        accident_official = parse_summary(accident_book["ACC_2"], "accidents")
        casualty_official = parse_summary(casualty_book["Vict_2"], "casualties")

        def validate_summary(official: dict, key: str, values: list[dict], count_field: str, road_km_field: str, rate_field: str):
            for point in values:
                summary_key = (key, point["year"])
                reference = official.get(summary_key)
                if reference is None:
                    raise RuntimeError(f"Missing official aggregate {summary_key}")
                if point[count_field] != reference["count"]:
                    raise RuntimeError(f"Count reconciliation failed for {summary_key}: {point[count_field]} != {reference['count']}")
                if abs(point[road_km_field] - reference["roadKm"]) > 0.05:
                    raise RuntimeError(f"Road-km reconciliation failed for {summary_key}: {point[road_km_field]} != {reference['roadKm']}")
                if abs(point[rate_field] - reference["per100Km"]) > 0.02:
                    raise RuntimeError(f"Rate reconciliation failed for {summary_key}: {point[rate_field]} != {reference['per100Km']}")

        for region in region_output:
            validate_summary(
                accident_official, f"region:{region['name']}", region["values"],
                "accidents", "accidentsRoadKm", "accidentsPer100Km",
            )
            validate_summary(
                casualty_official, f"region:{region['name']}", region["values"],
                "seriousCasualties", "seriousCasualtiesRoadKm", "seriousCasualtiesPer100Km",
            )
        for province in province_output:
            validate_summary(
                accident_official, f"province:{province['name']}", province["values"],
                "accidents", "accidentsRoadKm", "accidentsPer100Km",
            )
            validate_summary(
                casualty_official, f"province:{province['name']}", province["values"],
                "seriousCasualties", "seriousCasualtiesRoadKm", "seriousCasualtiesPer100Km",
            )
        validate_summary(accident_official, "belgium:België", belgium_output, "accidents", "accidentsRoadKm", "accidentsPer100Km")
        validate_summary(casualty_official, "belgium:België", belgium_output, "seriousCasualties", "seriousCasualtiesRoadKm", "seriousCasualtiesPer100Km")

        output = {
            "metadata": {
                "years": list(YEARS),
                "municipalityCount": len(municipalities_output),
                "source": "Statbel — Verkeersongevallen 2017–2025 per gemeente en per 100 km weg",
                "sourceUrl": "https://statbel.fgov.be/nl/themas/mobiliteit/verkeer/verkeersongevallen",
                "accidentsFileUrl": ACCIDENTS_URL,
                "casualtiesFileUrl": CASUALTIES_URL,
                "accidentDefinition": "Aantal verkeersongevallen op de openbare weg met lichamelijke letsels waarbij minstens één motorvoertuig betrokken was; ongevallen met uitsluitend materiële schade zijn uitgesloten.",
                "seriousCasualtyDefinition": "Aantal doden ter plaatse, dodelijk gewonden en zwaargewonden bij verkeersongevallen waarbij minstens één motorvoertuig betrokken was. Lichtgewonden zijn niet opgenomen in deze indicator.",
                "denominatorDefinition": "Afzonderlijke wegkilometerdenominatoren uit de twee Statbel-bronbestanden per gemeente, op basis van OpenStreetMap. OSM 2023 voor 2017–2023, OSM 2024 voor 2024 en OSM 2025 voor 2025. De ratio per 100 km weg is geen maat voor verkeersvolume of voertuigkilometers.",
                "methodologyNote": "Ongevallen worden geteld op basis van politierapporten voor ongevallen met lichamelijk letsel. Een ongeval met meerdere weggebruikers telt als één ongeval. De bronwaarden per 100 km worden behouden; gewest-, provincie- en Belgische ratio's worden berekend als de som van aantallen gedeeld door de som van wegkilometers, niet als het gemiddelde van gemeentelijke ratio's.",
                "license": "Statbel Open Data; vrij hergebruik voor commerciële en niet-commerciële doeleinden met bronvermelding.",
            },
            "municipalities": municipalities_output,
            "provinces": province_output,
            "regions": region_output,
            "belgium": belgium_output,
        }
        OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(
            f"Imported {len(municipalities_output)} municipalities × {len(YEARS)} years; "
            f"{len(province_output)} provinces, {len(region_output)} regions; all official aggregates reconcile."
        )
    finally:
        accident_book.close()
        casualty_book.close()


if __name__ == "__main__":
    main()
