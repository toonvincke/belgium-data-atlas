#!/usr/bin/env python3
"""Generate the static Statbel Census 2021 commuting dataset for Belgium Insight."""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROBE_SCRIPT = ROOT / "scripts/probe_statbel_commuting_matrix.py"
PROBE_DIR = ROOT / "statbel-commuting-matrix-probe"
OUTPUT = ROOT / "src/data/generated/statbel-commuting-2021.json"

SOURCE_PAGE = "https://statbel.fgov.be/nl/themas/bevolking/arbeidsmarkt/werkgelegenheid"
SOURCE_WORKBOOK = (
    "https://statbel.fgov.be/sites/default/files/files/documents/"
    "Census2021/T01_BE_LPW_REFNIS_07JAN25_NL.xlsx"
)
CROSSWALK = (
    "https://statbel.fgov.be/sites/default/files/files/opendata/Nuts/"
    "Note%20REFNIS-NUTS%202025-NL.pdf"
)
METHODOLOGY = (
    "https://statbel.fgov.be/sites/default/files/files/documents/"
    "Census2021/CENSUS_LM_methodology_BE_NL.pdf"
)
LICENSE_URL = "https://statbel.fgov.be/sites/default/files/files/opendata/Licence%20open%20data_NL.pdf"


def main() -> None:
    subprocess.run([sys.executable, str(PROBE_SCRIPT)], cwd=ROOT, check=True)
    report = json.loads((PROBE_DIR / "report.json").read_text(encoding="utf-8"))
    required = report["validation"]
    if (
        required["sourceMunicipalities"] != 581
        or required["currentMunicipalities"] != 565
        or required["destinationTotalsReconciled"] != 581
        or required["destinationTotalFailures"] != 0
        or not required["matrixSumPreserved"]
        or not required["published_Brussels_balance_matches"]
        or not required["published_Antwerp_2021_pre_merger_balance_matches"]
        or not required["published_Leuven_local_share_matches"]
    ):
        raise RuntimeError(f"Source validation failed: {required}")

    with (PROBE_DIR / "municipal-commuting-indicators-2021-2025-geography.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        rows = list(csv.DictReader(handle))

    municipalities = []
    for row in rows:
        municipalities.append({
            "id": row["nis_code"],
            "name": row["municipality"],
            "employedResidents": int(row["employed_residents"]),
            "workersAtWorkplace": int(row["workers_at_workplace"]),
            "localWorkers": int(row["residents_working_in_same_current_municipality"]),
            "netCommutingBalance": int(row["net_commuting_balance"]),
            "shareOfWorkplaceWorkersLivingLocallyPercent": float(
                row["share_of_workplace_workers_living_locally_percent"]
            ),
            "workplaceNotAssignedToMunicipality": int(
                row["workplace_known_only_above_municipality_level_or_unknown"]
            ),
        })

    workbook = report["workbook"]
    assigned = sum(item["workersAtWorkplace"] for item in municipalities)
    unassigned = sum(item["workplaceNotAssignedToMunicipality"] for item in municipalities)
    workplace_total = assigned + unassigned
    metadata = {
        "datasetId": "statbel-census-commuting-2021",
        "title": "Census 2021 — werkende bevolking naar verblijfplaats en gemeente van tewerkstelling",
        "publisher": "Statbel (Algemene Directie Statistiek - Statistics Belgium)",
        "sourcePageUrl": SOURCE_PAGE,
        "sourceWorkbookUrl": SOURCE_WORKBOOK,
        "crosswalkUrl": CROSSWALK,
        "methodologyUrl": METHODOLOGY,
        "license": (
            "Statbel Open Data-licentie (22 oktober 2015): kosteloos, niet-exclusief "
            "en wereldwijd hergebruik; vermeld Statbel als bron en de datum van laatste bijwerking."
        ),
        "licenseUrl": LICENSE_URL,
        "attribution": (
            "Bron: Statbel, Census 2021, werkende bevolking naar verblijfplaats "
            "en gemeente van tewerkstelling."
        ),
        "referenceYear": 2021,
        "referencePeriod": "1 januari 2021",
        "geography": "565 huidige gemeenten; 581 Census 2021-gemeenten geharmoniseerd via officiële REFNIS 2025-overgangen",
        "municipalityCount": len(municipalities),
        "sourceMunicipalityCount": workbook["old_municipality_count"],
        "sourceMatrixCells": workbook["matrix_cells_before_aggregation"],
        "currentMatrixCells": workbook["matrix_cells_after_aggregation"],
        "matrixSum": workbook["matrix_sum_after_aggregation"],
        "workplaceInBelgiumTotal": workplace_total,
        "workplaceAssignedToMunicipality": assigned,
        "workplaceNotAssignedToMunicipality": unassigned,
        "workplaceMunicipalityCoveragePercent": round(assigned / workplace_total * 100, 4),
        "retrievedAt": datetime.now(timezone.utc).isoformat(),
        "definitions": {
            "employedResidents": "Werkende personen met woonplaats in de gemeente.",
            "workersAtWorkplace": "Werkende personen met werkplaats in de gemeente.",
            "localWorkers": "Werkende personen die in dezelfde huidige gemeente wonen en werken.",
            "netCommutingBalance": "Werkende personen met werkplaats in de gemeente min werkende inwoners. Positief betekent netto inkomende pendel.",
            "shareOfWorkplaceWorkersLivingLocallyPercent": "Lokale werkenden gedeeld door alle werkenden met werkplaats in de gemeente, maal 100.",
            "workplaceNotAssignedToMunicipality": "Werkende inwoners van wie de werkplaats niet op gemeentelijk niveau kon worden toegewezen; niet verdeeld of geïmputeerd.",
        },
        "methodologyNote": (
            "De werkplaats wordt in de Census in hoofdzaak gekoppeld aan de vestiging "
            "waar de werknemer geregistreerd is. Dat kan het hoofdkantoor van de werkgever "
            "zijn en hoeft niet overeen te komen met de dagelijkse fysieke werkplek."
        ),
        "limitation": (
            "Een eenmalige Census-snapshot voor 2021, geen jaarlijkse tijdreeks. "
            f"{unassigned:,} werkplaatsen in België ({100 - assigned / workplace_total * 100:.2f}%) "
            "zijn niet op gemeentelijk niveau toegewezen en worden niet verdeeld."
        ),
        "validation": {
            "sourceMunicipalities": workbook["old_municipality_count"],
            "currentMunicipalities": workbook["current_municipality_count"],
            "destinationTotalsReconciled": workbook["destination_total_reconciliations"],
            "destinationTotalFailures": workbook["destination_total_reconciliation_failures"],
            "matrixSumPreserved": (
                workbook["matrix_sum_before_aggregation"]
                == workbook["matrix_sum_after_aggregation"]
            ),
            "statbelBenchmarks": report["benchmarks"],
        },
    }

    payload = {"metadata": metadata, "municipalities": municipalities}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "municipalities": len(municipalities),
        "workplaceAssignedToMunicipality": assigned,
        "workplaceNotAssignedToMunicipality": unassigned,
        "coveragePercent": metadata["workplaceMunicipalityCoveragePercent"],
        "retrievedAt": metadata["retrievedAt"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
