#!/usr/bin/env python3
"""Import Statbel's official municipal population-density series (1992-2026).

Historical municipalities are harmonised to the current 565 municipality codes.
For merged municipalities, density is recomputed as combined population divided
by combined area, using only values published in the same official Statbel file.
"""
from __future__ import annotations

import json
import math
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from ingest_statbel_population import as_code, current_code, YEARS

ROOT = Path(__file__).resolve().parents[1]
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
POPULATION_PATH = ROOT / "src/data/generated/statbel-population-1992-2026.json"
OUTPUT_PATH = ROOT / "src/data/generated/statbel-population-density-1992-2026.json"
SOURCE_PAGE = "https://statbel.fgov.be/nl/themas/bevolking/bevolkingsdichtheid"
ATTRIBUTION = (
    "Source: Statbel (Directorate-General Statistics - Statistics Belgium), "
    "Population density by municipality 1992-2026."
)


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self.href: str | None = None
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            self.links.append((" ".join(" ".join(self.text).split()), self.href))
            self.href = None
            self.text = []


def download_source() -> tuple[bytes, str]:
    request = urllib.request.Request(
        SOURCE_PAGE,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (compatible; BelgiumDataAtlas/1.0; "
                "+https://github.com/toonvincke/belgium-data-atlas)"
            )
        },
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        html = response.read().decode("utf-8", errors="replace")

    parser = LinkParser()
    parser.feed(html)
    matches = [
        href for label, href in parser.links
        if "dicht" in label.lower()
        and ("1992" in label or "2026" in label or "gemeente" in label.lower())
    ]
    if not matches:
        raise SystemExit("Could not find Statbel's municipal density workbook link on the source page.")

    url = urllib.parse.urljoin(SOURCE_PAGE, matches[0])
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumDataAtlas-data-ingestion/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = response.read()
        final_url = response.geturl()
    if len(payload) < 100_000:
        raise SystemExit(f"Statbel density workbook is unexpectedly small: {len(payload)} bytes")
    return payload, final_url


def main() -> None:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    current_ids = {str(item["id"]).zfill(5) for item in municipalities}
    municipality_by_id = {str(item["id"]).zfill(5): item for item in municipalities}
    if len(current_ids) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(current_ids)}")

    population_data = json.loads(POPULATION_PATH.read_text(encoding="utf-8"))
    population_by_id = {row["id"]: row for row in population_data["municipalities"]}
    if set(population_by_id) != current_ids:
        raise SystemExit("Population reference file does not cover the same 565 current municipalities.")

    payload, source_file = download_source()
    workbook = load_workbook(filename=__import__("io").BytesIO(payload), read_only=True, data_only=True)
    output: dict[str, dict[str, list[float]]] = {
        code: {"densityByYear": [], "areaKm2ByYear": []} for code in current_ids
    }
    national_checks: list[dict[str, Any]] = []
    source_rows_by_year: dict[str, int] = {}

    try:
        for index, year in enumerate(YEARS):
            sheet_name = str(year)
            if sheet_name not in workbook.sheetnames:
                raise SystemExit(f"Missing Statbel density worksheet: {sheet_name}")
            sheet = workbook[sheet_name]

            header_row_index = None
            headers: list[str] = []
            for row_index, row in enumerate(sheet.iter_rows(values_only=True), start=1):
                values = [str(value).strip() if value is not None else "" for value in row]
                required = ["Level", "Woonplaats", "Bevolking", "Oppervlakte in km²", "Inwoners/km²"]
                if all(label in values for label in required):
                    header_row_index = row_index
                    headers = values
                    break
            if header_row_index is None:
                raise SystemExit(f"Could not locate density headers in worksheet {year}.")

            columns = {label: headers.index(label) for label in [
                "Level", "Woonplaats", "Bevolking", "Oppervlakte in km²", "Inwoners/km²"
            ]}
            aggregates: dict[str, list[float]] = {}
            country: tuple[int, float, float] | None = None
            source_rows = 0

            for row in sheet.iter_rows(min_row=header_row_index + 1, values_only=True):
                # The numeric NIS identifier is published in the "Level" column; "Woonplaats" is the label.
                code = as_code(row[columns["Level"]] if len(row) > columns["Level"] else None)
                if code == "01000":
                    country = (
                        int(row[columns["Bevolking"]]),
                        float(row[columns["Oppervlakte in km²"]]),
                        float(row[columns["Inwoners/km²"]]),
                    )
                    continue
                if not code or len(code) != 5 or code.endswith("000") or code in {"03001", "20001", "20002"}:
                    continue

                target = current_code(code, year)
                if target not in current_ids:
                    raise SystemExit(
                        f"Unexpected municipality code {code} -> {target} in {year}; "
                        "the official REFNIS crosswalk needs review."
                    )
                population = int(row[columns["Bevolking"]])
                area = float(row[columns["Oppervlakte in km²"]])
                density = float(row[columns["Inwoners/km²"]])
                if population < 0 or area <= 0 or not math.isfinite(density):
                    raise SystemExit(f"Invalid density values for NIS {code} in {year}.")
                if abs(population / area - density) > 0.11:
                    raise SystemExit(f"Population/area does not reconcile with source density for {code} in {year}.")

                aggregate = aggregates.setdefault(target, [0.0, 0.0])
                aggregate[0] += population
                aggregate[1] += area
                source_rows += 1

            if country is None:
                raise SystemExit(f"Belgium total row is missing in {year}.")
            missing = sorted(current_ids - set(aggregates))
            extra = sorted(set(aggregates) - current_ids)
            if missing or extra or len(aggregates) != 565:
                raise SystemExit(
                    f"{year}: expected 565 current municipalities; got {len(aggregates)}. "
                    f"Missing: {missing[:15]}; unexpected: {extra[:15]}"
                )

            total_population = sum(values[0] for values in aggregates.values())
            total_area = sum(values[1] for values in aggregates.values())
            country_population, country_area, country_density = country
            if total_population != country_population:
                raise SystemExit(
                    f"{year}: municipal population {total_population:,} does not match "
                    f"Statbel Belgium total {country_population:,}."
                )
            if abs(total_area - country_area) > 0.1:
                raise SystemExit(
                    f"{year}: municipal area {total_area:.4f} km² does not match "
                    f"Statbel Belgium area {country_area:.4f} km²."
                )
            calculated_country_density = total_population / total_area
            if abs(calculated_country_density - country_density) > 0.11:
                raise SystemExit(f"{year}: national population density does not reconcile.")

            for code, (population, area) in aggregates.items():
                reference_population = population_by_id[code]["populationByYear"][index]
                if int(population) != int(reference_population):
                    raise SystemExit(
                        f"{year}: density workbook population for {code} does not match "
                        "the already validated Statbel population series."
                    )
                output[code]["densityByYear"].append(round(population / area, 1))
                output[code]["areaKm2ByYear"].append(round(area, 6))

            source_rows_by_year[str(year)] = source_rows
            national_checks.append({
                "year": year,
                "population": country_population,
                "areaKm2": round(country_area, 6),
                "densityPerKm2": round(country_density, 1),
            })
            print(
                f"{year}: {source_rows} source municipality rows -> 565 current municipalities; "
                f"population, area and national density reconcile."
            )
    finally:
        workbook.close()

    rows = [
        {"id": code, "name": municipality_by_id[code]["name"], **values}
        for code, values in sorted(output.items())
    ]
    result = {
        "metadata": {
            "datasetId": "statbel-population-density-municipality-1992-2026",
            "title": "Bevolkingsdichtheid per gemeente, 1992-2026",
            "publisher": "Statbel (Algemene Directie Statistiek - Statistics Belgium)",
            "sourcePage": SOURCE_PAGE,
            "sourceFile": source_file,
            "license": "Statbel Open Data; free of charge and without restriction for commercial and non-commercial reuse, subject to the source's terms.",
            "attribution": ATTRIBUTION,
            "referencePeriod": "Population density on 1 January, 1992-2026",
            "geography": "565 Belgian municipalities, harmonised to 2025 REFNIS nomenclature",
            "unit": "inhabitants per km²",
            "retrievedAt": datetime.now(timezone.utc).isoformat(),
            "recordCount": len(rows),
            "yearCount": len(YEARS),
            "years": YEARS,
            "sourceRowsByYear": source_rows_by_year,
            "nationalChecks": national_checks,
        },
        "municipalities": rows,
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Validated {len(rows)} municipalities across {len(YEARS)} years.")
    print(f"Wrote {OUTPUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
