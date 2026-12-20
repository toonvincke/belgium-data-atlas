#!/usr/bin/env python3
"""Import annual active VAT-registered units by current Belgian municipality (2008–2024)."""
from __future__ import annotations

import csv
import io
import json
import subprocess
import tempfile
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
OUTPUT_PATH = ROOT / "src/data/generated/statbel-active-vat-units-2008-2025.json"
BASE_URL = "https://statbel.fgov.be/sites/default/files/files/opendata/btw-plichtige/rechtsvorm/"

YEARS = list(range(2008, 2026))
# Exact Belgian totals from Statbel's be.STAT annual active-VAT-registered-units table.
EXPECTED_BELGIUM_TOTALS = {
    2008: 755654, 2009: 763828, 2010: 779789, 2011: 797775,
    2012: 814159, 2013: 823843, 2014: 849456, 2015: 869662,
    2016: 905903, 2017: 941991, 2018: 976309, 2019: 1010635,
    2020: 1050768, 2021: 1094607, 2022: 1143403, 2023: 1169062,
    2024: 1187819, 2025: 1202139,
}
OFFICIAL_TOTALS_SOURCE = (
    "https://bestat.statbel.fgov.be/bestat/crosstable.xhtml?"
    "view=c4416dbb-faa9-4aac-b953-8b8b649ec437"
)
OFFICIAL_HISTORICAL_TOTALS_SOURCE = (
    "https://bestat.statbel.fgov.be/bestat/crosstable.xhtml?"
    "view=65f84e55-27d9-4ad9-9ced-daca788e8696"
)
EXPECTED_REGIONAL_TOTALS = {
    2008: {"Vlaanderen": 456669, "Brussel": 80058, "Wallonië": 209721, "foreign": 9008, "unknown": 198},
    2009: {"Vlaanderen": 462694, "Brussel": 80771, "Wallonië": 210411, "foreign": 9784, "unknown": 168},
    2010: {"Vlaanderen": 472853, "Brussel": 82606, "Wallonië": 213316, "foreign": 10871, "unknown": 143},
    2011: {"Vlaanderen": 483962, "Brussel": 84876, "Wallonië": 217383, "foreign": 11433, "unknown": 121},
    2012: {"Vlaanderen": 493260, "Brussel": 87358, "Wallonië": 221751, "foreign": 11675, "unknown": 115},
    2013: {"Vlaanderen": 497550, "Brussel": 88731, "Wallonië": 223852, "foreign": 13615, "unknown": 95},
    2014: {"Vlaanderen": 511288, "Brussel": 94436, "Wallonië": 229157, "foreign": 14491, "unknown": 84},
    2015: {"Vlaanderen": 524615, "Brussel": 97173, "Wallonië": 232977, "foreign": 14831, "unknown": 66},
    2016: {"Vlaanderen": 547504, "Brussel": 101131, "Wallonië": 241000, "foreign": 16215, "unknown": 53},
    2017: {"Vlaanderen": 570344, "Brussel": 104705, "Wallonië": 248776, "foreign": 18123, "unknown": 43},
    2018: {"Vlaanderen": 593089, "Brussel": 108243, "Wallonië": 255426, "foreign": 19517, "unknown": 34},
    2019: {"Vlaanderen": 617685, "Brussel": 110825, "Wallonië": 260742, "foreign": 21351, "unknown": 32},
    2020: {"Vlaanderen": 646596, "Brussel": 113194, "Wallonië": 269278, "foreign": 21652, "unknown": 48},
    2021: {"Vlaanderen": 679105, "Brussel": 115541, "Wallonië": 279435, "foreign": 20489, "unknown": 37},
    2022: {"Vlaanderen": 714083, "Brussel": 118286, "Wallonië": 290406, "foreign": 20604, "unknown": 24},
    2023: {"Vlaanderen": 735285, "Brussel": 119084, "Wallonië": 295897, "foreign": 18771, "unknown": 25},
    2024: {"Vlaanderen": 747395, "Brussel": 122725, "Wallonië": 299890, "foreign": 17793, "unknown": 16},
    2025: {"Vlaanderen": 755670, "Brussel": 125226, "Wallonië": 304406, "foreign": 16826, "unknown": 11},
}
SOURCE_PAGE = (
    "https://statbel.fgov.be/en/themes/enterprises/vat-registered-businesses/"
    "vat-registered-enterprises"
)

# Old municipality NIS codes valid through 2018 -> NIS codes valid from 2019.
MAP_2018_TO_2019: dict[str, str] = {}
MERGERS_2019 = {
    "45068": ["45017", "45057"],       # Kruisem
    "44085": ["44072", "44080", "44036"],  # Lievegem
    "72042": ["72040", "71047"],       # Oudsbergen
    "72043": ["72025", "72029"],       # Pelt
    "12041": ["12030", "12034"],       # Puurs-Sint-Amands
    "44083": ["44011", "44049"],       # Deinze
    "44084": ["44001", "44029"],       # Aalter
}
for new_code, old_codes in MERGERS_2019.items():
    for old_code in old_codes:
        MAP_2018_TO_2019[old_code] = new_code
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
    "11002": ["11002", "11007"],      # Antwerpen + Borsbeek
    "23106": ["23023", "23024", "23032"],  # Pajottegem
    "37021": ["37012", "37018"],      # Wingene + Ruiselede
    "37022": ["37007", "37015"],      # Tielt + Meulebeke
    "44086": ["44012", "44048"],      # Nazareth-De Pinte
    "44087": ["44034", "44073"],      # Lochristi + Wachtebeke
    "44088": ["44040", "44043"],      # Merelbeke-Melle
    "46029": ["46014", "44045"],      # Lokeren + Moerbeke
    "46030": ["46003", "46013", "11056"],  # Beveren-Kruibeke-Zwijndrecht
    "71071": ["71069", "71057"],      # Tessenderlo-Ham
    "71072": ["71022", "73040"],      # Hasselt + Kortessem
    "73110": ["73006", "73032"],      # Bilzen-Hoeselt
    "73111": ["73009", "73083"],      # Tongeren-Borgloon
    "82039": ["82003", "82005"],      # Bastogne + Bertogne
}
for new_code, old_codes in MERGERS_2025.items():
    for old_code in old_codes:
        MAP_2019_TO_2025[old_code] = new_code


def current_code(source_code: str, year: int) -> str:
    if year <= 2018:
        source_code = MAP_2018_TO_2019.get(source_code, source_code)
    if year <= 2024:
        source_code = MAP_2019_TO_2025.get(source_code, source_code)
    return source_code


def export_rows(database: Path, table: str) -> list[dict[str, str]]:
    result = subprocess.run(
        ["mdb-export", "-d", "|", str(database), table],
        text=True,
        capture_output=True,
        check=True,
    )
    return list(csv.DictReader(io.StringIO(result.stdout), delimiter="|"))


def source_url(year: int) -> str:
    # Statbel's 2019 archive is named without the MDB qualifier; all other
    # annual MDB archives follow the stable TF_VAT_NACE_MDB_<YEAR>.zip pattern.
    if year == 2019:
        filename = "TF_VAT_NACE_2019.zip"
    elif year == 2025:
        filename = "TF_VAT_NACE_MDB_Nace2008_2025.zip"
    else:
        filename = f"TF_VAT_NACE_MDB_{year}.zip"
    return BASE_URL + filename


def load_year(year: int, temp_dir: Path) -> tuple[dict[str, int], dict[str, int]]:
    url = source_url(year)
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
    if len(payload) < 100_000:
        raise RuntimeError(f"{year}: Statbel archive unexpectedly small ({len(payload)} bytes)")

    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        mdb_names = [name for name in archive.namelist() if name.lower().endswith(".mdb")]
        if len(mdb_names) != 1:
            raise RuntimeError(f"{year}: expected one MDB file in {url}; found {mdb_names}")
        mdb_name = mdb_names[0]
        database = temp_dir / mdb_name
        database.write_bytes(archive.read(mdb_name))

    table_names = subprocess.run(
        ["mdb-tables", "-1", str(database)],
        text=True,
        capture_output=True,
        check=True,
    ).stdout.splitlines()
    table = next(
        (name for name in table_names if name.upper() == f"TF_VAT_NACE_{year}"),
        None,
    )
    if table is None:
        raise RuntimeError(f"{year}: data table TF_VAT_NACE_{year} not found: {table_names}")

    rows = export_rows(database, table)
    municipality_counts: dict[str, int] = defaultdict(int)
    special_counts: dict[str, int] = defaultdict(int)
    source_codes: set[str] = set()

    for row in rows:
        code = str(row.get("CD_REFNIS", "")).strip()
        if not code:
            raise RuntimeError(f"{year}: row without CD_REFNIS: {row}")
        source_codes.add(code)
        value = float(row.get("MS_NUM_VAT") or 0)
        if value < 0 or not value.is_integer():
            raise RuntimeError(f"{year}: invalid active VAT unit count: {row}")
        count = int(value)

        if code in {"-----", "XXXXX"}:
            special_counts[code] += count
            continue
        if not (len(code) == 5 and code.isdigit()):
            raise RuntimeError(f"{year}: unexpected non-municipal REFNIS code {code!r}")

        target = current_code(code, year)
        municipality_counts[target] += count

    return dict(municipality_counts), dict(special_counts)


def main() -> None:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_by_id = {str(item["id"]).zfill(5): item for item in municipalities}
    current_ids = set(municipality_by_id)
    if len(current_ids) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(current_ids)}")

    municipality_series = {code: [] for code in current_ids}
    province_names = sorted({item["province"] for item in municipalities if item.get("province") and item["region"] != "Brussel"})
    province_series: dict[str, list[int]] = {name: [] for name in province_names}
    region_series: dict[str, list[int]] = defaultdict(list)
    national_series = []
    foreign_series = []
    unknown_series = []
    year_validation = []

    with tempfile.TemporaryDirectory() as temp:
        temp_dir = Path(temp)
        for year in YEARS:
            counts, special = load_year(year, temp_dir)
            missing = sorted(current_ids - set(counts))
            unexpected = sorted(set(counts) - current_ids)
            if missing or unexpected or len(counts) != 565:
                raise RuntimeError(
                    f"{year}: expected exactly 565 mapped municipalities; "
                    f"found {len(counts)}. Missing={missing[:20]}, unexpected={unexpected[:20]}"
                )

            foreign = special.get("-----", 0)
            unknown = special.get("XXXXX", 0)
            municipal_total = sum(counts.values())
            national_total = municipal_total + foreign + unknown
            expected_total = EXPECTED_BELGIUM_TOTALS[year]
            if national_total != expected_total:
                raise RuntimeError(
                    f"{year}: Statbel national total mismatch. "
                    f"Municipalities + foreign + unknown = {national_total:,}; "
                    f"official be.STAT total = {expected_total:,}"
                )

            province_totals: dict[str, int] = defaultdict(int)
            region_totals: dict[str, int] = defaultdict(int)
            for code, count in counts.items():
                municipality = municipality_by_id[code]
                region_totals[municipality["region"]] += count
                province = municipality.get("province")
                if province and municipality["region"] != "Brussel":
                    province_totals[province] += count
                municipality_series[code].append(count)

            expected = EXPECTED_REGIONAL_TOTALS[year]
            for region in ("Vlaanderen", "Wallonië", "Brussel"):
                if region_totals.get(region, 0) != expected[region]:
                    raise RuntimeError(
                        f"{year}: {region} total {region_totals.get(region, 0):,} "
                        f"does not match official Statbel total {expected[region]:,}"
                    )
            if foreign != expected["foreign"] or unknown != expected["unknown"]:
                raise RuntimeError(
                    f"{year}: foreign/unknown totals {foreign:,}/{unknown:,} "
                    f"do not match official Statbel values {expected['foreign']:,}/{expected['unknown']:,}"
                )

            for province in province_series:
                province_series[province].append(province_totals.get(province, 0))
            for region in ("Vlaanderen", "Wallonië", "Brussel"):
                region_series[region].append(region_totals.get(region, 0))

            national_series.append(expected_total)
            foreign_series.append(foreign)
            unknown_series.append(unknown)
            year_validation.append({
                "year": year,
                "municipalityCount": len(counts),
                "municipalTotal": municipal_total,
                "foreign": foreign,
                "unknown": unknown,
                "belgiumTotal": national_total,
                "officialBelgiumTotal": expected_total,
                "matchesOfficialTotal": True,
            })
            print(
                f"{year}: 565/565 municipalities; municipal={municipal_total:,}; "
                f"foreign={foreign:,}; unknown={unknown:,}; Belgium={national_total:,}"
            )

    output = {
        "metadata": {
            "datasetId": "statbel-active-vat-units-municipality-2008-2025",
            "title": "Actieve btw-plichtige ondernemingen per gemeente",
            "publisher": "Statbel (Algemene Directie Statistiek - Statistics Belgium)",
            "sourcePage": SOURCE_PAGE,
            "officialTotalsSource": OFFICIAL_TOTALS_SOURCE,
            "officialHistoricalTotalsSource": OFFICIAL_HISTORICAL_TOTALS_SOURCE,
            "sourceArchivePattern": BASE_URL + "TF_VAT_NACE_MDB_<YEAR>.zip (2019 uses TF_VAT_NACE_2019.zip; 2025 uses TF_VAT_NACE_MDB_Nace2008_2025.zip)",
            "license": "Creative Commons Naamsvermelding 4.0 Internationaal (CC BY 4.0)",
            "licenseUrl": "https://creativecommons.org/licenses/by/4.0/",
            "referencePeriod": "Actieve btw-plichtige eenheden op 31 december van elk jaar",
            "classificationNote": "Voor 2008–2025 is de NACE-BEL 2008-archiefversie gebruikt. Statbel publiceert voor 2025 ook een NACE-BEL 2025-bestand; de NACE-BEL 2008-versie is gekozen om de volledige tijdreeks op één classificatie te houden.",
            "years": YEARS,
            "latestMunicipalYear": 2025,
            "geography": "565 Belgische gemeenten, geharmoniseerd naar de REFNIS-indeling 2025",
            "dataUnit": "Actieve btw-plichtige juridische eenheden (natuurlijke personen en rechtspersonen)",
            "definition": "Aantal eenheden dat op 31 december van het referentiejaar actief btw-plichtig is.",
            "locationNote": "De geografische toewijzing is de locatie van de maatschappelijke zetel. Dit is geen telling van vestigingen, werkplekken of werknemers.",
            "aggregationNote": "Alle NACE-activiteiten en rechtsvormen worden opgeteld. Provincie- en gewesttotalen zijn sommen van de huidige gemeentelijke waarden. Buitenland en onbekende locatie worden niet aan een gemeente, provincie of gewest toegewezen; ze blijven apart opgenomen voor de Belgische totaalaansluiting.",
            "crosswalkNote": "Historische REFNIS-codes worden omgezet naar de huidige gemeentelijke codes met de 2019- en 2025-gemeentewijzigingen. Aantallen van voorgangers worden opgeteld; er worden geen waarden geschat of geïnterpoleerd.",
            "nationalValidation": "Voor elk jaar zijn de totalen van de 565 gemeenten, de drie gewesten, buitenland en onbekende locatie exact vergeleken met de rechtstreeks gepubliceerde Statbel be.STAT-totalen.",
        },
        "municipalities": [
            {
                "id": code,
                "name": municipality_by_id[code]["name"],
                "province": municipality_by_id[code].get("province"),
                "region": municipality_by_id[code]["region"],
                "values": [
                    {"year": year, "activeUnits": municipality_series[code][index]}
                    for index, year in enumerate(YEARS)
                ],
            }
            for code in sorted(current_ids)
        ],
        "provinces": [
            {
                "name": name,
                "region": next(
                    item["region"] for item in municipalities if item.get("province") == name
                ),
                "values": [
                    {"year": year, "activeUnits": province_series[name][index]}
                    for index, year in enumerate(YEARS)
                ],
            }
            for name in sorted(province_series)
        ],
        "regions": [
            {
                "name": name,
                "values": [
                    {"year": year, "activeUnits": region_series[name][index]}
                    for index, year in enumerate(YEARS)
                ],
            }
            for name in ("Vlaanderen", "Wallonië", "Brussel")
        ],
        "belgium": [
            {
                "year": year,
                "activeUnits": national_series[index],
                "foreign": foreign_series[index],
                "unknown": unknown_series[index],
            }
            for index, year in enumerate(YEARS)
        ],
        "validation": year_validation,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(
        f"Wrote {OUTPUT_PATH.relative_to(ROOT)} with {len(municipalities)} municipalities, "
        f"{len(YEARS)} years and {len(year_validation)} official total checks."
    )


if __name__ == "__main__":
    main()
