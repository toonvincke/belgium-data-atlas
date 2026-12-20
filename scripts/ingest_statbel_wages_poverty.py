#!/usr/bin/env python3
"""Import Statbel regional wages and EU-SILC poverty/inequality indicators."""
from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from pathlib import Path
from urllib.request import Request, urlopen
import zipfile

WAGE_API_URL = "https://bestat.statbel.fgov.be/bestat/api/views/a7a748a8-15aa-439e-8664-f024950728d7/result/JSON"
POVERTY_ZIP_URL = "https://statbel.fgov.be/sites/default/files/files/opendata/TF_SOC_SILC_SDG/TF_SOC_SILC_SDG.zip"

REGIONS = {
    "02000": {"name": "Vlaanderen", "sourceName": "Vlaams Gewest"},
    "03000": {"name": "Wallonië", "sourceName": "Waals Gewest"},
    "04000": {"name": "Brussel", "sourceName": "Brussels Hoofdstedelijk Gewest"},
}
REGION_CODE_BY_SOURCE = {item["sourceName"]: code for code, item in REGIONS.items()}
PROVINCES = {
    "10000": {"name": "Antwerpen", "sourceName": "Provincie Antwerpen", "regionCode": "02000"},
    "20001": {"name": "Vlaams-Brabant", "sourceName": "Provincie Vlaams-Brabant", "regionCode": "02000"},
    "30000": {"name": "West-Vlaanderen", "sourceName": "Provincie West-Vlaanderen", "regionCode": "02000"},
    "40000": {"name": "Oost-Vlaanderen", "sourceName": "Provincie Oost-Vlaanderen", "regionCode": "02000"},
    "70000": {"name": "Limburg", "sourceName": "Provincie Limburg", "regionCode": "02000"},
    "20002": {"name": "Waals-Brabant", "sourceName": "Provincie Waals-Brabant", "regionCode": "03000"},
    "50000": {"name": "Henegouwen", "sourceName": "Provincie Henegouwen", "regionCode": "03000"},
    "60000": {"name": "Luik", "sourceName": "Provincie Luik", "regionCode": "03000"},
    "80000": {"name": "Luxemburg", "sourceName": "Provincie Luxemburg", "regionCode": "03000"},
    "90000": {"name": "Namen", "sourceName": "Provincie Namen", "regionCode": "03000"},
}
PROVINCE_CODE_BY_SOURCE = {item["sourceName"]: code for code, item in PROVINCES.items()}
YEARS = tuple(range(2021, 2026))

INDICATORS = {
    "arope": {
        "sourcePrefix": "AROPE EU2030",
        "label": "Risico op armoede of sociale uitsluiting (AROPE)",
        "unit": "%",
        "definition": "Aandeel van de bevolking met minstens één van deze situaties: risico op monetaire armoede, lage werkintensiteit of ernstige materiële en sociale deprivatie.",
        "provinceAvailable": True,
    },
    "arop": {
        "sourcePrefix": "AROP -",
        "label": "Risico op monetaire armoede (AROP)",
        "unit": "%",
        "definition": "Aandeel van de bevolking met een equivalent beschikbaar inkomen onder de armoededrempel (60% van het nationale mediane equivalent beschikbare inkomen).",
        "provinceAvailable": True,
    },
    "lwi": {
        "sourcePrefix": "LWI EU2030",
        "label": "Lage werkintensiteit (LWI)",
        "unit": "%",
        "definition": "Aandeel van de bevolking dat leeft in een huishouden waar volwassenen op arbeidsleeftijd minder dan 20% van hun potentiële werktijd hebben gewerkt.",
        "provinceAvailable": True,
    },
    "smsd": {
        "sourcePrefix": "SMSD -",
        "label": "Ernstige materiële en sociale deprivatie (SMSD)",
        "unit": "%",
        "definition": "Aandeel van de bevolking dat minstens 7 van de 13 als noodzakelijk beschouwde goederen of activiteiten niet kan veroorloven.",
        "provinceAvailable": True,
    },
    "gini": {
        "sourcePrefix": "Gini-coëfficiënt",
        "label": "Gini-coëfficiënt",
        "unit": "punten (0–100)",
        "definition": "Maatstaf voor inkomensongelijkheid: 0 staat voor volledige gelijkheid en 100 voor maximale ongelijkheid.",
        "provinceAvailable": False,
    },
    "s80s20": {
        "sourcePrefix": "S80/S20-ratio",
        "label": "Inkomenskwintielratio (S80/S20)",
        "unit": "×",
        "definition": "Verhouding tussen het totale equivalente beschikbare inkomen van de rijkste 20% en dat van de armste 20%.",
        "provinceAvailable": False,
    },
}


def fetch(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
    with urlopen(request, timeout=120) as response:
        return response.read()


def build_wages() -> dict:
    payload = json.loads(fetch(WAGE_API_URL))
    facts = payload.get("facts", [])
    if len(facts) != 72:
        raise ValueError(f"Expected 72 Statbel wage facts, got {len(facts)}")
    code_by_region = {
        "Vlaams Gewest": "02000",
        "Waals Gewest": "03000",
        "Brussels Hoofdstedelijk Gewest": "04000",
    }
    regions = {
        code: {"name": meta["name"], "series": []}
        for code, meta in REGIONS.items()
    }
    seen = set()
    for fact in facts:
        year = int(fact["Jaar"])
        region_name = fact["Gewest"]
        code = code_by_region[region_name]
        key = (code, year)
        if key in seen:
            raise ValueError(f"Duplicate wage observation: {key}")
        seen.add(key)
        value = float(fact["Gemiddeld bruto maandloon"])
        if value <= 0:
            raise ValueError(f"Invalid wage value: {key} {value}")
        regions[code]["series"].append({"year": year, "value": value})
    for geography in regions.values():
        geography["series"].sort(key=lambda point: point["year"])
        if [point["year"] for point in geography["series"]] != list(range(1999, 2023)):
            raise ValueError(f"Incomplete wage series for {geography['name']}")
    expected_2022 = {"02000": 4028.0, "03000": 3794.0, "04000": 4748.0}
    for code, expected in expected_2022.items():
        actual = regions[code]["series"][-1]["value"]
        if actual != expected:
            raise ValueError(f"Wage reference value mismatch for {code}: {actual} != {expected}")
    return {
        "metadata": {
            "referenceYears": list(range(1999, 2023)),
            "latestYear": 2022,
            "unit": "euro per month (nominal)",
            "definition": "Gemiddeld bruto maandloon voor voltijds tewerkgestelde werknemers; referentiemaand oktober.",
            "populationNote": "De survey omvat voltijdse werknemers in ondernemingen met minstens 10 werknemers. Landbouw, visserij, openbaar bestuur, onderwijs, gezondheidszorg en andere persoonlijke diensten zijn in de algemene loonanalyse uitgesloten.",
            "wageNote": "Regelmatige premies (zoals nacht- en weekendpremies) zijn inbegrepen. Vakantiegeld, een dertiende maand en andere uitzonderlijke of niet-periodieke premies zijn uitgesloten.",
            "geographyNote": "Plaats van tewerkstelling: gewest waar de werknemer werkt. Geen gemeente-, provincie- of gemeenschapswaarden.",
            "nominalNote": "Bedragen zijn nominale eurobedragen en zijn niet gecorrigeerd voor inflatie.",
            "surveyNote": "Jaarlijkse loonstructuurenquête; in 2022 gebaseerd op meer dan 184.000 werknemers. Resultaten worden ongeveer 18 maanden na de referentieperiode gepubliceerd.",
            "sourceUrl": "https://statbel.fgov.be/en/themes/work-training/wages-and-labourcost/overview-belgian-wages-and-salaries",
            "apiUrl": WAGE_API_URL,
            "license": "Creative Commons Naamsvermelding 4.0 Internationaal (CC BY 4.0)",
            "licenseUrl": "https://creativecommons.org/licenses/by/4.0/",
        },
        "regions": regions,
    }


def indicator_id(source_name: str) -> str | None:
    normalized = " ".join(source_name.replace("\u00a0", " ").split())
    for key, metadata in INDICATORS.items():
        if normalized.startswith(metadata["sourcePrefix"]):
            return key
    return None


def parse_value(raw: str) -> float:
    return float(raw.strip().replace(",", "."))


def build_poverty() -> dict:
    payload = fetch(POVERTY_ZIP_URL)
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        filename = next(name for name in archive.namelist() if name.lower().endswith(".txt"))
        content = archive.read(filename).decode("utf-8-sig")
    rows = csv.DictReader(io.StringIO(content), delimiter="|")

    regions = {
        code: {"name": meta["name"], "level": "region", "values": {key: [] for key in INDICATORS}}
        for code, meta in REGIONS.items()
    }
    provinces = {
        code: {
            "name": meta["name"],
            "level": "province",
            "regionCode": meta["regionCode"],
            "values": {key: [] for key, indicator in INDICATORS.items() if indicator["provinceAvailable"]},
        }
        for code, meta in PROVINCES.items()
    }
    belgium = {"name": "België", "level": "country", "values": {key: [] for key in INDICATORS}}
    seen = set()

    for row in rows:
        year = int(row["DT_YR"])
        if year not in YEARS:
            continue
        indicator = indicator_id(row["CD_IND_NM_NL"])
        if not indicator:
            continue
        category = row["CD_CAT_NM_NL"]
        category_value = row["CD_CAT_VAL_NL"]
        if category not in ("Regio", "Provincie", "Land"):
            continue
        if not row["MS_VAL"].strip():
            raise ValueError(f"Missing selected SILC value: {year}, {indicator}, {category}, {category_value}")
        value = parse_value(row["MS_VAL"])
        point = {"year": year, "value": value}
        if category == "Regio":
            code = REGION_CODE_BY_SOURCE.get(category_value)
            if not code:
                raise ValueError(f"Unknown SILC region: {category_value}")
            target = regions[code]["values"][indicator]
        elif category == "Provincie":
            if category_value == "Brussels Hoofdstedelijk Gewest":
                continue
            code = PROVINCE_CODE_BY_SOURCE.get(category_value)
            if not code:
                raise ValueError(f"Unknown SILC province: {category_value}")
            if indicator not in provinces[code]["values"]:
                continue
            target = provinces[code]["values"][indicator]
        else:
            if category_value != "België":
                raise ValueError(f"Unknown SILC country: {category_value}")
            target = belgium["values"][indicator]
        key = (category, code if category != "Land" else "BE", indicator, year)
        if key in seen:
            raise ValueError(f"Duplicate SILC observation: {key}")
        seen.add(key)
        target.append(point)

    for collection in (regions, provinces, {"BE": belgium}):
        for geography in collection.values():
            for indicator, series in geography["values"].items():
                if len(series) != len(YEARS):
                    raise ValueError(f"Incomplete SILC series for {geography['name']} {indicator}: {len(series)}")
                series.sort(key=lambda point: point["year"])

    expected_2025 = {
        ("BE", "arope"): 16.5,
        ("BE", "arop"): 10.9,
        ("BE", "lwi"): 11.0,
        ("BE", "smsd"): 4.9,
        ("BE", "gini"): 23.4,
        ("BE", "s80s20"): 3.3,
        ("02000", "arope"): 11.4,
        ("03000", "arope"): 20.0,
        ("04000", "arope"): 33.6,
    }
    lookup = {"BE": belgium["values"], **{code: item["values"] for code, item in regions.items()}}
    for (code, indicator), expected in expected_2025.items():
        actual = lookup[code][indicator][-1]["value"]
        if abs(actual - expected) > 0.05:
            raise ValueError(f"SILC reference value mismatch for {code} {indicator}: {actual} != {expected}")

    return {
        "metadata": {
            "referenceYears": list(YEARS),
            "latestYear": 2025,
            "methodologyBreakYear": 2019,
            "disposableIncomeDefinitionChangeYear": 2021,
            "surveySampleHouseholds": 6000,
            "surveySamplePersons": 11000,
            "surveyResponseRatePercent": 60,
            "surveyNote": "EU-SILC is an annual sample survey of private households (about 6,000 households and 11,000 people; response rate around 60%). Regional and provincial estimates are subject to sampling uncertainty; year-to-year differences are not automatically statistically significant.",
            "methodologyNote": "The SILC methodology was thoroughly revised in 2019. From SILC 2021, real property withholding tax is included in disposable income. The implemented series starts in 2021 to avoid mixing earlier methodologies.",
            "geographyNote": "Directly published values are available for the 3 regions. Province values are published for AROPE, AROP, LWI and SMSD; Gini and S80/S20 are available at region level only. No municipality or Community-level values are published.",
            "aggregationNote": "Statbel explicitly warns that these indicator values cannot be aggregated. Only the directly published region, province and Belgium values are used; no rates are summed, averaged or inferred.",
            "sourceUrl": "https://statbel.fgov.be/en/open-data/sdg-indicators-living-conditions",
            "methodologyUrl": "https://statbel.fgov.be/en/themes/households/poverty-and-living-conditions/risk-poverty-or-social-exclusion",
            "dataUrl": POVERTY_ZIP_URL,
            "license": "Creative Commons Naamsvermelding 4.0 Internationaal (CC BY 4.0)",
            "licenseUrl": "https://creativecommons.org/licenses/by/4.0/",
        },
        "indicators": INDICATORS,
        "belgium": belgium,
        "regions": regions,
        "provinces": provinces,
    }


def main() -> None:
    root = Path(__file__).resolve().parents[1] / "src/data/generated"
    root.mkdir(parents=True, exist_ok=True)
    wages = build_wages()
    poverty = build_poverty()
    (root / "statbel-regional-wages.json").write_text(json.dumps(wages, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (root / "statbel-poverty-inequality.json").write_text(json.dumps(poverty, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Imported Statbel wages: 3 regions × 24 years; poverty/inequality: 6 indicators × 5 years, 3 regions and 10 provinces where published.")


if __name__ == "__main__":
    main()
