#!/usr/bin/env python3
"""Build a validated, current-municipality Statbel household car-ownership dataset."""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import probe_statbel_household_car_ownership as probe  # noqa: E402

OUTPUT = ROOT / "src/data/generated/statbel-household-car-ownership-2017-2025.json"
HOUSEHOLD_TYPE_IDS = {
    "alleenwonenden": "single",
    "samenwonendeparenzonderthuiswonendkind": "couplesWithoutChildren",
    "samenwonendeparenmetthuiswonendekinderen": "couplesWithChildren",
    "alleenstaandeouders": "singleParent",
    "anderetypeshuishoudens": "other",
}
METHODOLOGY_URL = "https://statbel.fgov.be/nl/themas/datalab/wagenbezit-huishoudens"
METHODOLOGY_NOTE = (
    "Statbel DataLab gebruikt een experimentele administratieve koppeling van het Rijksregister, "
    "de DIV-voertuigregistratie en Belcotax. Niet alle bedrijfswagens kunnen aan een huishouden "
    "worden gekoppeld. De methodologische analyse van 2019 raamde ongeveer 150.000 ontbrekende "
    "salariswagens (circa 3% van het gekoppelde voertuigbestand)."
)
INTERPRETATION_NOTE = (
    "Het gemiddeld aantal wagens is het aantal aan huishoudens gekoppelde wagens gedeeld door "
    "het aantal huishoudens in de bron. Het is geen maat voor voertuiggebruik en geen volledige "
    "telling van alle bedrijfswagens."
)

def main() -> None:
    probe.OUT_DIR.mkdir(parents=True, exist_ok=True)
    downloads = {
        name: probe.download_workbook(name, spec)
        for name, spec in probe.WORKBOOKS.items()
    }
    validation = probe.analyse()

    headers, rows = probe.read_sheet(probe.WORKBOOKS["municipal"]["path"])
    index = {name: i for i, name in enumerate(headers)}
    current_codes = {
        probe.code5(item["id"])
        for item in json.loads(probe.MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    }
    years = validation["years"]
    household_types = validation["householdTypes"]
    categories = validation["carCategories"]

    # Aggregate historical source municipalities into the current 565 municipalities.
    aggregated: dict[tuple[int, str, str, str], list[int]] = defaultdict(lambda: [0, 0])
    for row in rows:
        if not any(value is not None for value in row):
            continue
        year = probe.integer(row[index["cd_year"]], "year")
        source_code = probe.code5(row[index["cd_refnis"]])
        target_code = (
            probe.MAP_2019_TO_2025.get(source_code, source_code)
            if year <= 2024
            else source_code
        )
        if target_code not in current_codes:
            raise RuntimeError(f"Unknown current municipality after REFNIS mapping: {source_code} → {target_code}")
        household_key = probe.normalise(row[index["cd_hh_type_nl"]])
        category = probe.car_category(row[index["cd_cars_per_hh"]])
        households = probe.integer(row[index["ms_tot_hh"]], "households")
        cars = probe.integer(row[index["ms_tot_cars"]], "cars")
        aggregated[(year, target_code, household_key, category)][0] += households
        aggregated[(year, target_code, household_key, category)][1] += cars

    municipality_data: dict[str, dict[str, Any]] = {}
    for municipality_id in sorted(current_codes):
        year_data: dict[str, Any] = {}
        for year in years:
            by_household_type: dict[str, Any] = {}
            total_households_by_car = {category: 0 for category in categories}
            total_cars_by_car = {category: 0 for category in categories}

            for household_type in household_types:
                household_key = household_type["key"]
                type_households_by_car = {}
                type_cars_by_car = {}
                for category in categories:
                    households, cars = aggregated.get(
                        (year, municipality_id, household_key, category),
                        (0, 0),
                    )
                    type_households_by_car[category] = households
                    type_cars_by_car[category] = cars
                    total_households_by_car[category] += households
                    total_cars_by_car[category] += cars

                type_total_households = sum(type_households_by_car.values())
                type_total_cars = sum(type_cars_by_car.values())
                type_no_car = type_households_by_car["0"]
                by_household_type[HOUSEHOLD_TYPE_IDS[household_key]] = {
                    "totalHouseholds": type_total_households,
                    "totalCars": type_total_cars,
                    "householdsWithoutCar": type_no_car,
                    "householdsWithoutCarPct": (
                        round(type_no_car / type_total_households * 100, 4)
                        if type_total_households
                        else None
                    ),
                    "carsPerHousehold": (
                        round(type_total_cars / type_total_households, 4)
                        if type_total_households
                        else None
                    ),
                    "householdsByCars": type_households_by_car,
                    "carsByCars": type_cars_by_car,
                }

            total_households = sum(total_households_by_car.values())
            total_cars = sum(total_cars_by_car.values())
            if total_households <= 0:
                raise RuntimeError(f"No households for municipality {municipality_id}, year {year}")
            no_car_households = total_households_by_car["0"]
            year_data[str(year)] = {
                "totalHouseholds": total_households,
                "totalCars": total_cars,
                "householdsWithoutCar": no_car_households,
                "householdsWithoutCarPct": round(no_car_households / total_households * 100, 4),
                "carsPerHousehold": round(total_cars / total_households, 4),
                "householdsByCars": total_households_by_car,
                "carsByCars": total_cars_by_car,
                "byHouseholdType": by_household_type,
            }
        municipality_data[municipality_id] = year_data

    if len(municipality_data) != 565:
        raise RuntimeError(f"Expected 565 current municipalities, found {len(municipality_data)}")

    source_workbooks = [
        {
            "name": name,
            "url": result["sourceUrl"],
            "sourcePageUrl": result["sourcePageUrl"],
            "sha256": result["download"]["sha256"],
            "bytes": result["download"]["contentLength"],
        }
        for name, result in downloads.items()
    ]
    metadata = {
        "title": "Wagenbezit van huishoudens per gemeente",
        "sourcePageUrl": probe.WORKBOOKS["municipal"]["sourcePageUrl"],
        "methodologyUrl": METHODOLOGY_URL,
        "sourceWorkbooks": source_workbooks,
        "referencePeriod": "2017–2025 (jaarlijkse referentiejaren)",
        "license": (
            "Statbel Open Data-licentie (22 oktober 2015): kosteloos hergebruik met "
            "bronvermelding en vermelding van wijzigingen."
        ),
        "methodologyNote": METHODOLOGY_NOTE,
        "interpretationNote": INTERPRETATION_NOTE,
        "validation": {
            "municipalities": validation["municipalities"],
            "years": validation["years"],
            "sourceMunicipalitiesByYear": validation["sourceMunicipalitiesByYear"],
            "currentMunicipalityCoverageByYear": validation["currentMunicipalityCoverageByYear"],
            "historicalCodesAggregatedByYear": validation["historicalCodesAggregatedByYear"],
            "missingMunicipalCombinationsByYear": validation["missingMunicipalCombinationsByYear"],
            "geographiesReconciled": validation["geographiesReconciled"],
            "municipalToProvinceAndNationalComparisons": validation["municipalToProvinceAndNationalComparisons"],
            "allGeographicTotalsReconcile": validation["allGeographicTotalsReconcile"],
            "missingCombinationsAreZeroValidatedByProvincialTotals": validation["missingCombinationsAreZeroValidatedByProvincialTotals"],
            "publishedBenchmarks": validation["publishedBenchmarks"],
        },
    }
    dataset = {
        "metadata": metadata,
        "years": years,
        "householdTypes": [
            {
                "id": HOUSEHOLD_TYPE_IDS[item["key"]],
                "key": item["key"],
                "label": item["label"],
            }
            for item in household_types
        ],
        "carCategories": categories,
        "national": validation["nationalSummaryByYear"],
        "data": municipality_data,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(dataset, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "municipalities": len(municipality_data),
        "years": years,
        "bytes": OUTPUT.stat().st_size,
        "allGeographicTotalsReconcile": validation["allGeographicTotalsReconcile"],
        "sourceWorkbooks": source_workbooks,
    }, ensure_ascii=False))

if __name__ == "__main__":
    main()
