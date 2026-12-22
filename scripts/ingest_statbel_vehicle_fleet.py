#!/usr/bin/env python3
"""Build the production municipal vehicle-fleet JSON from the validated source probe.

Only categories with complete 565-municipality coverage and exact national reconciliation
(including Statbel's separate 'onbekend' row) are exported. Unavailable categories are
deliberately omitted rather than converted to zero.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROBE_PATH = ROOT / "artifacts/statbel-vehicle-fleet-probe.json"
OUT = ROOT / "src/data/generated/statbel-vehicle-fleet-2016-2026.json"

INCLUDED_CATEGORIES = {
    "passengerCars": "Personenwagens",
    "goodsVehicles": "Voertuigen voor goederenvervoer",
    "agriculturalTractors": "Landbouwtrekkers",
    "specialVehicles": "Speciale voertuigen",
    "motorcycles": "Motorfietsen",
    "trailers": "Aanhangwagens",
}

EXCLUDED_CATEGORIES = {
    "busesAndCoaches": "Niet opgenomen: Statbel publiceert voor deze categorie geen numerieke waarde voor alle gemeenten.",
    "tractors": "Niet opgenomen: de gemeentelijke dekking is niet volledig voor alle jaren.",
    "otherOrMissing": "Niet opgenomen in de vergelijkbare tijdreeks: 2016–2018 bevat minstens één ontbrekende gemeentewaarde.",
    "vehicleFleetTotal": "Niet berekend: de som van alle voertuigcategorieën zou ontbrekende bronwaarden als nul moeten behandelen.",
    "allCategoriesTotal": "Niet opgenomen: de volledige categorie-som is niet voor elke gemeente gepubliceerd.",
}

LICENSE = (
    "Statbel Open Data-licentie (22 oktober 2015): kosteloos, niet-exclusief en wereldwijd hergebruik; "
    "vermeld Statbel als bron en de datum van laatste bijwerking. "
    "https://statbel.fgov.be/sites/default/files/files/opendata/Licence%20open%20data_NL.pdf"
)

def integer_if_whole(value: Any) -> int | float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)) and float(value).is_integer():
        return int(value)
    return value

def main() -> None:
    if not PROBE_PATH.exists():
        raise RuntimeError(f"Missing validated probe report: {PROBE_PATH}")
    report = json.loads(PROBE_PATH.read_text(encoding="utf-8"))
    summary = report["summary"]

    if not summary["allYearsMapTo565CurrentMunicipalities"]:
        raise RuntimeError("Not every source year maps to the 565 current municipalities.")
    if not summary["allYearsPassengerCarsFullyCovered"]:
        raise RuntimeError("Passenger-car values are not available for all 565 municipalities in every year.")
    if not summary["allYearsPassengerCarsNationallyReconciled"]:
        raise RuntimeError("Passenger-car municipal values plus the explicit unknown row do not reconcile nationally.")
    if summary["nationalMismatches"]:
        raise RuntimeError(f"Source totals contain mismatches: {summary['nationalMismatches'][:5]}")

    years = summary["yearsValidated"]
    municipality_geo: dict[str, dict[str, str]] = {}
    data: dict[str, dict[str, dict[str, int | float | None]]] = {}
    national: dict[str, dict[str, Any]] = {}

    for annual in report["annualResults"]:
        year = annual["year"]
        if annual["currentMunicipalityCoverage"] != 565:
            raise RuntimeError(f"{year}: expected 565 current municipalities.")
        for category in INCLUDED_CATEGORIES:
            if annual["coverage"][category]["numericMunicipalities"] != 565:
                raise RuntimeError(f"{year}: {category} is not available for all municipalities.")
            if annual["nationalComparisons"][category]["status"] != "match":
                raise RuntimeError(f"{year}: {category} does not reconcile to the official national total.")

        for municipality_code, record in annual["municipalData"].items():
            if municipality_code not in municipality_geo:
                municipality_geo[municipality_code] = {
                    "name": record["name"],
                    "province": record["province"],
                    "region": record["region"],
                }
            data.setdefault(municipality_code, {})[str(year)] = {
                category: integer_if_whole(record[category])
                for category in INCLUDED_CATEGORIES
            }

        national[str(year)] = {
            "officialTotals": {
                category: integer_if_whole(annual["nationalComparisons"][category]["officialNationalTotal"])
                for category in INCLUDED_CATEGORIES
            },
            "municipalSums": {
                category: integer_if_whole(annual["nationalComparisons"][category]["municipalSum"])
                for category in INCLUDED_CATEGORIES
            },
            "unassignedMunicipality": {
                category: integer_if_whole(annual["unknownMunicipalitySums"].get(category))
                for category in INCLUDED_CATEGORIES
            },
            "reconciledSums": {
                category: integer_if_whole(annual["nationalComparisons"][category]["municipalPlusUnknownSum"])
                for category in INCLUDED_CATEGORIES
            },
            "differences": {
                category: integer_if_whole(annual["nationalComparisons"][category]["difference"])
                for category in INCLUDED_CATEGORIES
            },
        }

    if len(municipality_geo) != 565 or len(data) != 565:
        raise RuntimeError(f"Expected 565 municipality records, found {len(data)}.")
    for code, municipality_years in data.items():
        if sorted(map(int, municipality_years)) != years:
            raise RuntimeError(f"{code}: incomplete year series.")

    payload = {
        "metadata": {
            "title": "Statbel-voertuigenpark per gemeente",
            "sourcePageUrl": report["sourcePageUrl"],
            "sourceWorkbooks": summary["workbooksDownloaded"],
            "retrievedAt": report["retrievedAt"],
            "referenceDate": "1 augustus van het referentiejaar",
            "populationReferenceDate": "1 januari van hetzelfde jaar",
            "license": LICENSE,
            "methodologyNote": (
                "Dit zijn voertuigen volgens de gemeente van inschrijving, niet noodzakelijk de woonplaats "
                "van de eigenaar of de plaats waar het voertuig wordt gebruikt. Voertuigen ingeschreven op "
                "naam van een leasingmaatschappij worden aan de gemeente van haar maatschappelijke zetel "
                "toegewezen. De officiële categorie 'onbekend' wordt apart bewaard en nooit aan gemeenten "
                "toegerekend."
            ),
            "perCapitaNote": (
                "Personenwagens per 1.000 inwoners is berekend met de personenwagens op 1 augustus en de "
                "Statbel-bevolking op 1 januari van hetzelfde jaar. Dit is een geregistreerde wagenparkmaat, "
                "geen zuivere maat voor autobezit door inwoners."
            ),
            "includedCategories": INCLUDED_CATEGORIES,
            "excludedCategories": EXCLUDED_CATEGORIES,
            "unknownMunicipalityNote": (
                "Registraties waarvoor Statbel geen gemeente publiceert, blijven als afzonderlijk nationaal "
                "restsaldo bewaard; ze worden niet verdeeld over gemeenten, provincies of gewesten."
            ),
            "validation": {
                "municipalities": len(municipality_geo),
                "years": years,
                "allYearsMapTo565CurrentMunicipalities": summary["allYearsMapTo565CurrentMunicipalities"],
                "allYearsPassengerCarsFullyCovered": summary["allYearsPassengerCarsFullyCovered"],
                "allYearsPassengerCarsNationallyReconciled": summary["allYearsPassengerCarsNationallyReconciled"],
                "nationalMismatches": summary["nationalMismatches"],
                "nationalUnknownPassengerCarsByYear": {
                    str(item["year"]): integer_if_whole(item["unknownMunicipalitySums"]["passengerCars"])
                    for item in report["annualResults"]
                },
            },
        },
        "years": years,
        "categories": INCLUDED_CATEGORIES,
        "municipalityGeo": municipality_geo,
        "data": data,
        "national": national,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} bytes)")
    print(f"Validated {len(data)} municipalities across {len(years)} years and {len(INCLUDED_CATEGORIES)} complete categories.")

if __name__ == "__main__":
    main()
