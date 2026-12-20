#!/usr/bin/env python3
"""Import annual regional labour-market indicators from Statbel beSTAT."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.request import Request, urlopen

YEARS = tuple(range(2021, 2026))
BASE = "https://bestat.statbel.fgov.be/bestat/api/views"
VIEWS = {
    "employment": f"{BASE}/1a757232-67e0-46e0-b6d0-6c9a7e0b8ef1/result/JSON",
    "labour_market": f"{BASE}/16151038-f5d2-4435-96bd-85add60a006d/result/JSON",
}
FRENCH_REGIONS = {
    "Région de Bruxelles-Capitale": "BE10",
    "Région flamande": "BE2",
    "Région wallonne": "BE3",
}
ENGLISH_REGIONS = {
    "Brussels-Capital region": "BE10",
    "Flanders region": "BE2",
    "Walloon region": "BE3",
}
GEOGRAPHIES = {
    "BE": {"name": "België", "level": "country"},
    "BE10": {"name": "Brussel", "level": "region"},
    "BE2": {"name": "Vlaanderen", "level": "region"},
    "BE3": {"name": "Wallonië", "level": "region"},
}


def fetch_facts(url: str) -> list[dict]:
    request = Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
    with urlopen(request, timeout=90) as response:
        payload = json.loads(response.read())
    facts = payload.get("facts")
    if not isinstance(facts, list):
        raise ValueError(f"Unexpected Statbel beSTAT response at {url}")
    return facts


def geography_code(value: str | None, mapping: dict[str, str]) -> str:
    if value is None:
        return "BE"
    try:
        return mapping[value]
    except KeyError as exc:
        raise ValueError(f"Unexpected Statbel geography: {value!r}") from exc


def empty_series() -> dict[str, dict[str, float]]:
    return {
        code: {
            "employment20to64": {},
            "unemployment15to64": {},
            "activity15to64": {},
        }
        for code in GEOGRAPHIES
    }


def add_value(target: dict, geography: str, metric: str, year: int, value: object) -> None:
    if not isinstance(value, (int, float)):
        raise ValueError(f"Missing/non-numeric {metric} for {geography} in {year}: {value!r}")
    if not 0 <= float(value) <= 1:
        raise ValueError(f"Out-of-range Statbel rate for {metric}, {geography}, {year}: {value!r}")
    key = str(year)
    if key in target[geography][metric]:
        raise ValueError(f"Duplicate Statbel row for {metric}, {geography}, {year}")
    target[geography][metric][key] = round(float(value) * 100, 1)


def main() -> None:
    values = empty_series()

    for row in fetch_facts(VIEWS["employment"]):
        year = int(row["Année"])
        if year not in YEARS or row.get("Sexe") is not None or row.get("Total") != "Total":
            continue
        if row.get("Classe d’âge (15-19 / 20-64)") != "De 20 à 64 ans":
            continue
        geography = geography_code(row.get("Région"), FRENCH_REGIONS)
        add_value(values, geography, "employment20to64", year, row.get("Taux d’emploi"))

    for row in fetch_facts(VIEWS["labour_market"]):
        year = int(row["Year"])
        if year not in YEARS or row.get("Gender") is not None or row.get("Total") != "Total":
            continue
        geography = geography_code(row.get("Region"), ENGLISH_REGIONS)
        add_value(values, geography, "unemployment15to64", year, row.get("Unemployment rate"))
        add_value(values, geography, "activity15to64", year, row.get("Activity rate"))

    series = {}
    for code, geography in GEOGRAPHIES.items():
        series[code] = {
            **geography,
            **{
                metric: [
                    {"year": year, "value": values[code][metric][str(year)]}
                    for year in YEARS
                ]
                for metric in ("employment20to64", "unemployment15to64", "activity15to64")
            },
        }

    expected = len(GEOGRAPHIES) * len(YEARS)
    for metric in ("employment20to64", "unemployment15to64", "activity15to64"):
        actual = sum(len(item[metric]) for item in series.values())
        if actual != expected:
            raise ValueError(f"{metric}: expected {expected} values, found {actual}")

    payload = {
        "metadata": {
            "referenceYears": list(YEARS),
            "latestYear": YEARS[-1],
            "employmentAge": "20–64 jaar",
            "unemploymentAge": "15–64 jaar",
            "activityAge": "15–64 jaar",
            "methodologyBreakYear": 2021,
            "license": "Statbel Open Data-licentie (22 oktober 2015): kosteloos, niet-exclusief en wereldwijd hergebruik; vermeld Statbel als bron en de datum van laatste bijwerking.",
            "licenseUrl": "https://statbel.fgov.be/sites/default/files/files/opendata/Licence%20open%20data_NL.pdf",
            "geographyNote": "Statbel publiceert in deze tabellen België en de drie gewesten. Er zijn geen gemeentelijke, provinciale of gemeenschapswaarden; er wordt niet naar lagere niveaus omgerekend.",
            "surveyNote": "De Enquête naar de Arbeidskrachten (EAK/LFS) is een steekproefenquête. Schattingen hebben steekproef- en niet-steekproeffouten. De vergelijkbare reeks is beperkt tot 2021–2025 omdat de vragenlijst en IAO-definities in 2021 wijzigden.",
            "employmentSourceUrl": "https://bestat.statbel.fgov.be/bestat/crosstable.xhtml?view=1a757232-67e0-46e0-b6d0-6c9a7e0b8ef1",
            "unemploymentActivitySourceUrl": "https://bestat.statbel.fgov.be/bestat/crosstable.xhtml?view=16151038-f5d2-4435-96bd-85add60a006d",
            "methodologySourceUrl": "https://statbel.fgov.be/en/themes/work-training/labour-market/employment-and-unemployment",
        },
        "geographies": series,
    }

    output = Path(__file__).resolve().parents[1] / "src/data/generated/statbel-labour-market.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {output}: {expected} values per indicator across {len(GEOGRAPHIES)} geographies.")


if __name__ == "__main__":
    main()
