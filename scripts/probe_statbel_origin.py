#!/usr/bin/env python3
"""Audit and harmonise Statbel's official municipal population-by-origin workbook.

The generated JSON is a temporary source-audit artifact. It is not imported by
the application until the inventory decision and review are complete.
"""
from __future__ import annotations

import json
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from ingest_statbel_nationality_population import (
    GERMAN_SPEAKING_COMMUNITY_CODES,
    PROVINCE_CODES,
    REGION_CODES,
    current_code,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts"
PAGE_URL = "https://statbel.fgov.be/en/themes/population/structure-population/origin"
TARGET_LABEL = "origin per municipality"
WORKBOOK_PATH = OUT / "statbel-origin-per-municipality.xlsx"
REPORT_PATH = OUT / "statbel-origin-workbook-report.json"
DATA_PATH = OUT / "statbel-origin-harmonised-2000-2026.json"
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
POPULATION_PATH = ROOT / "src/data/generated/statbel-population-1992-2026.json"
NATIONALITY_PATH = ROOT / "src/data/generated/statbel-nationality-population-1992-2026.json"
YEARS = list(range(2000, 2027))


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[dict[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href is not None:
            self.links.append({"href": self._href, "text": " ".join(" ".join(self._text).split())})
            self._href = None
            self._text = []


def fetch(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Belgium-Data-Atlas-Source-Audit/1.0",
            "Accept": "text/html,application/xhtml+xml,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} for {url}")
        return response.read()


def as_int(value: Any, context: str) -> int:
    if value is None or isinstance(value, bool):
        raise RuntimeError(f"Missing/non-numeric value at {context}: {value!r}")
    number = int(value)
    if number != value:
        raise RuntimeError(f"Non-integer population value at {context}: {value!r}")
    if number < 0:
        raise RuntimeError(f"Negative population value at {context}: {number}")
    return number


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    html = fetch(PAGE_URL).decode("utf-8", errors="replace")
    if "support ID" in html or "enable JavaScript" in html:
        raise RuntimeError("Statbel returned an anti-bot challenge instead of the source page.")

    parser = LinkParser()
    parser.feed(html)
    candidates = [item for item in parser.links if item["text"].strip().lower() == TARGET_LABEL]
    if len(candidates) != 1:
        relevant = [
            item for item in parser.links
            if "origin" in item["text"].lower() or "herkomst" in item["text"].lower()
        ]
        raise RuntimeError(
            "Expected exactly one official 'Origin per municipality' link; "
            f"found {len(candidates)}. Relevant links: {json.dumps(relevant[:30], ensure_ascii=False)}"
        )

    download_url = candidates[0]["href"]
    if download_url.startswith("/"):
        download_url = "https://statbel.fgov.be" + download_url
    elif download_url.startswith("//"):
        download_url = "https:" + download_url
    if not download_url.startswith("https://statbel.fgov.be/"):
        raise RuntimeError(f"Unexpected non-Statbel download host: {download_url}")

    workbook_bytes = fetch(download_url)
    if len(workbook_bytes) < 100_000:
        raise RuntimeError(f"Downloaded workbook unexpectedly small: {len(workbook_bytes)} bytes")
    WORKBOOK_PATH.write_bytes(workbook_bytes)

    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_by_id = {str(item["id"]).zfill(5): item for item in municipalities}
    current_ids = set(municipality_by_id)
    if len(current_ids) != 565:
        raise RuntimeError(f"Expected 565 current municipalities, found {len(current_ids)}")
    if not GERMAN_SPEAKING_COMMUNITY_CODES.issubset(current_ids):
        raise RuntimeError("German-speaking Community codes do not match the current municipality catalogue.")

    population_data = json.loads(POPULATION_PATH.read_text(encoding="utf-8"))
    population_years = population_data["metadata"]["years"]
    population_by_id = {
        str(item["id"]).zfill(5): item["populationByYear"]
        for item in population_data["municipalities"]
    }
    if set(population_by_id) != current_ids:
        raise RuntimeError("Existing population series does not match the current municipality catalogue.")

    nationality_data = json.loads(NATIONALITY_PATH.read_text(encoding="utf-8"))
    nationality_years = nationality_data["years"]
    nationality_by_id = {
        str(item["id"]).zfill(5): item["nonBelgianPopulationByYear"]
        for item in nationality_data["municipalities"]
    }
    if set(nationality_by_id) != current_ids:
        raise RuntimeError("Nationality population series does not match the current municipality catalogue.")

    workbook = load_workbook(WORKBOOK_PATH, read_only=True, data_only=True)
    expected_sheets = {str(year) for year in YEARS}
    if not expected_sheets.issubset(set(workbook.sheetnames)):
        raise RuntimeError(f"Missing annual sheets: {sorted(expected_sheets - set(workbook.sheetnames))}")

    raw_counts: dict[str, int] = {}
    harmonised: dict[str, dict[str, list[int]]] = {
        code: {
            "belgianBackgroundBornInBelgium": [],
            "belgianBackgroundBornAbroad": [],
            "belgianBackgroundTotal": [],
            "belgianForeignBackgroundBornInBelgium": [],
            "belgianForeignBackgroundBornAbroad": [],
            "belgianForeignBackgroundTotal": [],
            "nonBelgianBornInBelgium": [],
            "nonBelgianBornAbroad": [],
            "nonBelgianTotal": [],
            "totalBornInBelgium": [],
            "totalBornAbroad": [],
            "totalPopulation": [],
        }
        for code in current_ids
    }
    aggregate_latest: dict[str, dict[str, list[int]]] = {}

    for year in YEARS:
        sheet = workbook[str(year)]
        rows = list(sheet.iter_rows(values_only=True))
        header_index = next(
            (
                index for index, row in enumerate(rows)
                if row and row[0] == "Place of residence" and row[1] == "NIS code"
            ),
            None,
        )
        if header_index is None:
            raise RuntimeError(f"{year}: could not find Place of residence / NIS code header.")

        source_municipalities: list[tuple[str, str, list[int]]] = []
        aggregate_rows: dict[int, list[int]] = {}
        for row in rows[header_index + 1:]:
            if not row or not isinstance(row[1], (int, float)):
                continue
            name = str(row[0]).strip()
            source_code = str(int(row[1])).zfill(5)
            values = [as_int(row[index], f"{year}/{source_code}/column-{index + 1}") for index in range(2, 23)]
            if int(source_code) == 1000 or int(source_code) in (2000, 3000, 4000):
                aggregate_rows[int(source_code)] = values
                continue
            if name.lower().startswith(("province of ", "arrondissement of ")):
                aggregate_rows[int(source_code)] = values
                continue
            if int(source_code) % 1000 == 0:
                aggregate_rows[int(source_code)] = values
                continue
            source_municipalities.append((source_code, name, values))

        expected_raw_count = 589 if year <= 2018 else 581 if year <= 2024 else 565
        source_codes = [item[0] for item in source_municipalities]
        if len(source_codes) != expected_raw_count or len(set(source_codes)) != expected_raw_count:
            raise RuntimeError(
                f"{year}: expected {expected_raw_count} unique raw municipalities; "
                f"found {len(source_codes)} rows / {len(set(source_codes))} unique codes."
            )
        if 1000 not in aggregate_rows:
            raise RuntimeError(f"{year}: missing official Belgium aggregate.")
        raw_counts[str(year)] = len(source_codes)

        belgium_values = aggregate_rows[1000]
        raw_sums = [sum(values[index] for _, _, values in source_municipalities) for index in range(21)]
        if raw_sums != belgium_values:
            raise RuntimeError(f"{year}: raw municipal sums do not reconcile to the official Belgium aggregate.")

        aggregated: dict[str, list[int]] = {}
        for source_code, name, values in source_municipalities:
            target_code = current_code(source_code, year)
            if target_code not in current_ids:
                raise RuntimeError(f"{year}: source NIS {source_code} ({name}) maps to unknown current code {target_code}.")
            if target_code not in aggregated:
                aggregated[target_code] = [0] * 21
            aggregated[target_code] = [
                current + value for current, value in zip(aggregated[target_code], values)
            ]

        if set(aggregated) != current_ids or len(aggregated) != 565:
            missing = sorted(current_ids - set(aggregated))
            extra = sorted(set(aggregated) - current_ids)
            raise RuntimeError(f"{year}: harmonisation coverage failure; missing={missing[:20]}, extra={extra[:20]}")

        pop_index = population_years.index(year)
        for code, values in aggregated.items():
            # Seven triplets: Belgian background, three foreign-background subgroups,
            # total foreign background, non-Belgian, and total population.
            for start in (0, 3, 6, 9, 12, 15, 18):
                if values[start] + values[start + 1] != values[start + 2]:
                    raise RuntimeError(f"{year}/{code}: birthplace split does not reconcile for triplet {start}.")
            if [sum(values[start + offset] for start in (3, 6, 9)) for offset in range(3)] != values[12:15]:
                raise RuntimeError(f"{year}/{code}: foreign-background subgroups do not reconcile.")
            if [values[offset] + values[12 + offset] + values[15 + offset] for offset in range(3)] != values[18:21]:
                raise RuntimeError(f"{year}/{code}: main origin groups do not reconcile to total population.")
            if values[20] != population_by_id[code][pop_index]:
                raise RuntimeError(
                    f"{year}/{code}: total population {values[20]} does not match "
                    f"the existing validated population series {population_by_id[code][pop_index]}."
                )
            nationality_index = nationality_years.index(year)
            if values[17] != nationality_by_id[code][nationality_index]:
                raise RuntimeError(
                    f"{year}/{code}: non-Belgian origin count {values[17]} does not match "
                    f"the validated nationality stock series {nationality_by_id[code][nationality_index]}."
                )

            target = harmonised[code]
            target["belgianBackgroundBornInBelgium"].append(values[0])
            target["belgianBackgroundBornAbroad"].append(values[1])
            target["belgianBackgroundTotal"].append(values[2])
            target["belgianForeignBackgroundBornInBelgium"].append(values[12])
            target["belgianForeignBackgroundBornAbroad"].append(values[13])
            target["belgianForeignBackgroundTotal"].append(values[14])
            target["nonBelgianBornInBelgium"].append(values[15])
            target["nonBelgianBornAbroad"].append(values[16])
            target["nonBelgianTotal"].append(values[17])
            target["totalBornInBelgium"].append(values[18])
            target["totalBornAbroad"].append(values[19])
            target["totalPopulation"].append(values[20])

        # Reconcile current region and province aggregates against official source rows.
        for region, aggregate_code in REGION_CODES.items():
            source_aggregate = aggregate_rows.get(int(aggregate_code))
            members = [code for code, item in municipality_by_id.items() if item["region"] == region]
            if source_aggregate is None or not members:
                raise RuntimeError(f"{year}: missing region aggregate or municipality membership for {region}.")
            calculated = [sum(aggregated[code][index] for code in members) for index in range(21)]
            if calculated != source_aggregate:
                raise RuntimeError(f"{year}: {region} aggregate does not reconcile to its municipalities.")

        # Province boundaries changed with the 2025 municipal mergers (notably
        # Beveren-Kruibeke-Zwijndrecht). Validate official province rows only
        # once the source and current municipal boundaries are aligned.
        if year >= 2025:
            for province, aggregate_code in PROVINCE_CODES.items():
                source_aggregate = aggregate_rows.get(int(aggregate_code))
                members = [code for code, item in municipality_by_id.items() if item["province"] == province]
                if source_aggregate is None or not members:
                    raise RuntimeError(f"{year}: missing province aggregate or municipality membership for {province}.")
                calculated = [sum(aggregated[code][index] for code in members) for index in range(21)]
                if calculated != source_aggregate:
                    raise RuntimeError(f"{year}: {province} aggregate does not reconcile to its municipalities.")

        if year == YEARS[-1]:
            aggregate_latest = {
                "belgium": {"values": belgium_values},
                "regions": {str(code): values for code, values in aggregate_rows.items() if code in (2000, 3000, 4000)},
                "provinces": {
                    province: aggregate_rows[int(code)]
                    for province, code in PROVINCE_CODES.items()
                },
                "germanSpeakingCommunity": {
                    key: sum(harmonised[code][key][-1] for code in GERMAN_SPEAKING_COMMUNITY_CODES)
                    for key in harmonised[next(iter(current_ids))]
                },
            }

    workbook.close()

    output = {
        "metadata": {
            "sourcePage": PAGE_URL,
            "sourceUrl": download_url,
            "referencePeriod": "2000–2026",
            "frequency": "annual; population on 1 January",
            "municipalityCount": 565,
            "years": YEARS,
            "rawMunicipalityCountsByYear": raw_counts,
            "definition": (
                "Statbel origin groups are based on current and first registered nationality and "
                "the first registered nationality of both parents. Country of birth is a separate "
                "background variable. Where parental information is incomplete, Statbel classifies "
                "a person as Belgian with a Belgian background unless evidence of foreign background exists."
            ),
            "note": (
                "This is origin, not a direct measure of migration or ethnicity. The foreign-background "
                "category includes people with Belgian nationality and may include people born in Belgium. "
                "Historical municipality values are harmonised to current 2025 boundaries; current province "
                "aggregates are therefore derived from the harmonised municipal values. Official province "
                "reconciliation is checked for 2025–2026, when geographic boundaries align."
            ),
        },
        "municipalities": [
            {
                "id": code,
                "name": municipality_by_id[code]["name"],
                "province": municipality_by_id[code]["province"],
                "region": municipality_by_id[code]["region"],
                **values,
            }
            for code, values in sorted(harmonised.items())
        ],
        "latestAggregates": aggregate_latest,
    }
    DATA_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    REPORT_PATH.write_text(json.dumps({
        "sourcePage": PAGE_URL,
        "downloadUrl": download_url,
        "downloadBytes": len(workbook_bytes),
        "sheetNames": workbook.sheetnames,
        "years": YEARS,
        "rawMunicipalityCountsByYear": raw_counts,
        "harmonisedMunicipalityCount": len(harmonised),
        "allYearsReconciled": True,
        "latestBelgiumValues": aggregate_latest["belgium"]["values"],
        "latestRegionValues": aggregate_latest["regions"],
        "latestProvinceValues": aggregate_latest["provinces"],
        "latestGermanSpeakingCommunityValues": aggregate_latest["germanSpeakingCommunity"],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "downloadUrl": download_url,
        "downloadBytes": len(workbook_bytes),
        "years": len(YEARS),
        "rawMunicipalityCounts": raw_counts,
        "harmonisedMunicipalityCount": len(harmonised),
        "allYearsReconciled": True,
        "report": str(REPORT_PATH.relative_to(ROOT)),
        "data": str(DATA_PATH.relative_to(ROOT)),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
