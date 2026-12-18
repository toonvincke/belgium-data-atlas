#!/usr/bin/env python3
"""Download and normalize Statbel municipal population data (1992-2026).

Historical municipal values are aggregated to the current 565 municipalities
using Statbel's official 2019 and 2025 REFNIS change tables. Every year is
validated against the official Belgian total before output is written.
"""
from __future__ import annotations

import json
import math
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
OUTPUT_PATH = ROOT / "src/data/generated/statbel-population-1992-2026.json"
SOURCE_PAGE = "https://statbel.fgov.be/en/themes/population/structure-population"
SOURCE_FILE = (
    "https://statbel.fgov.be/sites/default/files/files/documents/bevolking/"
    "5.1%20Structuur%20van%20de%20bevolking/Bevolking_per_gemeente.xlsx"
)
ATTRIBUTION = (
    "Source: Statbel (Directorate-General Statistics - Statistics Belgium), "
    "Population per municipality on 1 January, 1992-2026."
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

# Administrative code changes in 2019 where the municipality itself did not merge.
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

YEARS = list(range(1992, 2027))


def as_code(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, (int, float)) and float(value).is_integer():
        return str(int(value)).zfill(5)
    code = str(value).strip()
    if code.endswith(".0"):
        code = code[:-2]
    return code.zfill(5) if code.isdigit() else None


def current_code(source_code: str, year: int) -> str:
    if year <= 2018:
        source_code = MAP_2018_TO_2019.get(source_code, source_code)
        source_code = MAP_2019_TO_2025.get(source_code, source_code)
    elif year <= 2024:
        source_code = MAP_2019_TO_2025.get(source_code, source_code)
    return source_code


def main() -> None:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_by_id = {str(m["id"]).zfill(5): m for m in municipalities}
    current_ids = set(municipality_by_id)
    if len(current_ids) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(current_ids)}")

    request = urllib.request.Request(
        SOURCE_FILE,
        headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        if response.status != 200:
            raise SystemExit(f"Statbel download returned HTTP {response.status}")
        workbook_bytes = response.read()
    if len(workbook_bytes) < 100_000:
        raise SystemExit(f"Downloaded workbook is unexpectedly small: {len(workbook_bytes)} bytes")

    temp_path = ROOT / ".statbel-population-1992-2026.xlsx"
    temp_path.write_bytes(workbook_bytes)
    try:
        workbook = load_workbook(temp_path, read_only=True, data_only=True)
        result_by_id: dict[str, dict[str, list[int]]] = {
            code: {
                "populationByYear": [],
                "maleByYear": [],
                "femaleByYear": [],
            }
            for code in current_ids
        }

        for year in YEARS:
            sheet_name = f"Bevolking in {year}"
            if sheet_name not in workbook.sheetnames:
                raise SystemExit(f"Missing Statbel worksheet: {sheet_name}")
            sheet = workbook[sheet_name]

            header_row_index = None
            headers: list[str] = []
            for row_index, row in enumerate(sheet.iter_rows(values_only=True), start=1):
                values = [str(v).strip() if v is not None else "" for v in row]
                if "NIS code" in values and "Woonplaats" in values and "Totaal" in values:
                    header_row_index = row_index
                    headers = values
                    break
            if header_row_index is None:
                raise SystemExit(f"Could not locate the population header in {sheet_name}")

            col = {name: headers.index(name) for name in ["NIS code", "Woonplaats", "Mannen", "Vrouwen", "Totaal"]}
            aggregated: dict[str, list[int]] = {}
            belgium_total: int | None = None

            for row in sheet.iter_rows(min_row=header_row_index + 1, values_only=True):
                code = as_code(row[col["NIS code"]] if len(row) > col["NIS code"] else None)
                if code == "01000":
                    belgium_total = int(row[col["Totaal"]])
                    continue
                if not code or len(code) != 5 or code.endswith("000") or code in {"03001", "20001", "20002"}:
                    continue

                target = current_code(code, year)
                if target not in current_ids:
                    raise SystemExit(
                        f"Unexpected municipality code {code} -> {target} in {year}; "
                        "the official REFNIS crosswalk needs review."
                    )
                male = int(row[col["Mannen"]] or 0)
                female = int(row[col["Vrouwen"]] or 0)
                total = int(row[col["Totaal"]] or 0)
                if male + female != total:
                    raise SystemExit(f"Sex totals do not reconcile for NIS {code} in {year}")
                if target not in aggregated:
                    aggregated[target] = [0, 0, 0]
                aggregated[target][0] += male
                aggregated[target][1] += female
                aggregated[target][2] += total

            missing = sorted(current_ids - set(aggregated))
            extra = sorted(set(aggregated) - current_ids)
            if missing or extra or len(aggregated) != 565:
                raise SystemExit(
                    f"{year}: expected 565 municipalities; got {len(aggregated)}. "
                    f"Missing: {missing[:20]}; unexpected: {extra[:20]}"
                )
            if belgium_total is None:
                raise SystemExit(f"Belgium total row missing in {year}")
            summed_total = sum(values[2] for values in aggregated.values())
            if summed_total != belgium_total:
                raise SystemExit(
                    f"{year}: municipality total {summed_total:,} does not match "
                    f"Statbel Belgium total {belgium_total:,}"
                )

            for code, values in aggregated.items():
                target = result_by_id[code]
                target["maleByYear"].append(values[0])
                target["femaleByYear"].append(values[1])
                target["populationByYear"].append(values[2])
            print(f"{year}: 565/565 municipalities; total reconciles to {belgium_total:,}")

        workbook.close()
    finally:
        temp_path.unlink(missing_ok=True)

    output_rows = []
    for code, values in sorted(result_by_id.items()):
        output_rows.append({
            "id": code,
            "name": municipality_by_id[code]["name"],
            **values,
        })

    result = {
        "metadata": {
            "datasetId": "statbel-population-municipality-1992-2026",
            "title": "Bevolking per gemeente op 1 januari, 1992-2026",
            "publisher": "Statbel (Algemene Directie Statistiek - Statistics Belgium)",
            "sourcePage": SOURCE_PAGE,
            "sourceFile": SOURCE_FILE,
            "license": "Statbel Open Data; free of charge and without restriction for commercial and non-commercial reuse, subject to the source's terms.",
            "attribution": ATTRIBUTION,
            "referencePeriod": "Population on 1 January, 1992-2026",
            "geography": "565 Belgian municipalities, harmonised to 2025 REFNIS nomenclature",
            "retrievedAt": datetime.now(timezone.utc).isoformat(),
            "recordCount": len(output_rows),
            "yearCount": len(YEARS),
            "years": YEARS,
            "crosswalk": "Official Statbel REFNIS changes for 2019 and 2025; historical municipal counts are summed into the current municipality. Each year's 565-municipality total reconciles exactly to the official Belgium total.",
            "method": "Male, female and total population counts are summed for predecessor municipalities after applying the official REFNIS code crosswalk. No values are estimated or interpolated.",
        },
        "municipalities": output_rows,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Downloaded {len(workbook_bytes):,} bytes from Statbel.")
    print(f"Validated {len(output_rows)} municipalities across {len(YEARS)} years.")
    print(f"Output: {OUTPUT_PATH.relative_to(ROOT)} ({OUTPUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
