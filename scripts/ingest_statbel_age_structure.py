#!/usr/bin/env python3
"""Import and validate Statbel's 2026 municipal population age structure.

The source is a pipe-delimited TXT file in the official Statbel ZIP archive.
Nationality and marital-status dimensions are summed to obtain the resident
population by municipality, sex and single year of age. The resulting totals
must reconcile exactly with the existing Statbel 2026 municipality population
series before the file is written. This job is sequenced before other dataset commits
to avoid concurrent pushes to the same working branch.
"""
from __future__ import annotations

import csv
import io
import json
import re
import urllib.request
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
POPULATION_PATH = ROOT / "src/data/generated/statbel-population-1992-2026.json"
OUTPUT_PATH = ROOT / "src/data/generated/statbel-age-structure-2026.json"
PREVIEW_PATH = ROOT / "age-structure-probe/preview.json"
SOURCE_PAGE = "https://statbel.fgov.be/en/open-data?category=89"
SOURCE_FILE = (
    "https://statbel.fgov.be/sites/default/files/files/opendata/"
    "bevolking%20naar%20woonplaats%2C%20nationaliteit%20burgelijke%20staat%20"
    "%2C%20leeftijd%20en%20geslacht/TF_SOC_POP_STRUCT_2026.zip"
)
ATTRIBUTION = (
    "Source: Statbel (Statistics Belgium), Population by place of residence, "
    "nationality, marital status, age and sex, 1 January 2026."
)


def as_code(value: Any) -> str | None:
    if value is None:
        return None
    code = str(value).strip()
    if code.endswith(".0"):
        code = code[:-2]
    return code.zfill(5) if code.isdigit() else None


def as_age(value: Any) -> int:
    text = str(value).strip()
    match = re.match(r"^(\d+)", text)
    if not match:
        raise ValueError(f"Unexpected Statbel age code: {value!r}")
    return int(match.group(1))


def calculate_median(age_counts: dict[int, int]) -> float:
    total = sum(age_counts.values())
    if total <= 0:
        raise ValueError("Cannot calculate a median for an empty age distribution.")
    lower_index = (total - 1) // 2
    upper_index = total // 2
    cumulative = 0
    lower_age: int | None = None
    upper_age: int | None = None
    for age in sorted(age_counts):
        count = age_counts[age]
        next_cumulative = cumulative + count
        if lower_age is None and cumulative <= lower_index < next_cumulative:
            lower_age = age
        if upper_age is None and cumulative <= upper_index < next_cumulative:
            upper_age = age
        cumulative = next_cumulative
    if lower_age is None or upper_age is None:
        raise ValueError("Median positions were not covered by the age distribution.")
    return round((lower_age + upper_age) / 2, 1)


def download_source() -> tuple[list[str], list[dict[str, str]], int, str]:
    request = urllib.request.Request(
        SOURCE_FILE,
        headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
        final_url = response.geturl()
        print(f"Statbel download: HTTP {response.status}; {len(payload):,} bytes")
    if len(payload) < 10_000:
        raise SystemExit(f"Downloaded archive is unexpectedly small: {len(payload)} bytes")

    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        candidates = [
            name for name in archive.namelist()
            if name.lower().endswith((".txt", ".csv"))
        ]
        if len(candidates) != 1:
            raise SystemExit(f"Expected one text table in Statbel ZIP; found {candidates}")
        selected = candidates[0]
        text = archive.read(selected).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text), delimiter="|")
    required = {
        "CD_REFNIS", "CD_SEX", "CD_AGE", "MS_POPULATION",
        "CD_NATLTY", "CD_CIV_STS",
    }
    fields = set(reader.fieldnames or [])
    missing = sorted(required - fields)
    if missing:
        raise SystemExit(f"Statbel age table is missing required columns: {missing}")
    rows = list(reader)
    return list(reader.fieldnames or []), rows, len(payload), final_url


def main() -> None:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_by_id = {str(m["id"]).zfill(5): m for m in municipalities}
    current_ids = set(municipality_by_id)
    if len(current_ids) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(current_ids)}")

    population = json.loads(POPULATION_PATH.read_text(encoding="utf-8"))
    population_by_id = {
        str(row["id"]).zfill(5): int(row["populationByYear"][-1])
        for row in population["municipalities"]
    }
    if set(population_by_id) != current_ids:
        raise SystemExit("The 2026 population series does not cover the current 565 municipalities.")

    headers, rows, archive_bytes, final_url = download_source()
    counts: dict[str, dict[str, defaultdict[int, int]]] = {
        code: {"M": defaultdict(int), "F": defaultdict(int)}
        for code in current_ids
    }
    age_codes: set[int] = set()
    sex_codes: set[str] = set()
    included_rows = 0
    ignored_aggregate_rows = 0

    for row in rows:
        code = as_code(row.get("CD_REFNIS"))
        if code not in current_ids:
            ignored_aggregate_rows += 1
            continue
        sex = str(row.get("CD_SEX", "")).strip().upper()
        if sex == "T":
            continue
        if sex not in {"M", "F"}:
            raise SystemExit(f"Unexpected sex code for municipality {code}: {sex!r}")
        sex_codes.add(sex)
        age = as_age(row.get("CD_AGE"))
        value_text = str(row.get("MS_POPULATION", "")).strip()
        value = int(value_text) if value_text else 0
        if value < 0:
            raise SystemExit(f"Negative population count for municipality {code}, age {age}")
        counts[code][sex][age] += value
        age_codes.add(age)
        included_rows += 1

    missing = sorted(current_ids - {code for code, by_sex in counts.items() if sum(sum(v.values()) for v in by_sex.values()) > 0})
    if missing:
        raise SystemExit(f"Age structure is missing {len(missing)} municipalities: {missing[:20]}")
    if sex_codes != {"F", "M"}:
        raise SystemExit(f"Expected male and female records; found sex codes {sorted(sex_codes)}")
    if not age_codes:
        raise SystemExit("No numeric age categories were found.")

    age_values = sorted(age_codes)
    output_rows = []
    mismatches = []
    for code in sorted(current_ids):
        by_sex = counts[code]
        male = [int(by_sex["M"].get(age, 0)) for age in age_values]
        female = [int(by_sex["F"].get(age, 0)) for age in age_values]
        combined = {age: int(by_sex["M"].get(age, 0) + by_sex["F"].get(age, 0)) for age in age_values}
        total = sum(combined.values())
        expected = population_by_id[code]
        if total != expected:
            mismatches.append({"id": code, "ageStructureTotal": total, "populationSeriesTotal": expected, "difference": total - expected})
        output_rows.append({
            "id": code,
            "name": municipality_by_id[code]["name"],
            "population": total,
            "medianAge": calculate_median(combined),
            "maleByAge": male,
            "femaleByAge": female,
        })

    if mismatches:
        raise SystemExit(
            "Age-structure totals do not reconcile with Statbel's 2026 municipal population series. "
            f"{len(mismatches)} mismatches; first examples: {mismatches[:10]}"
        )
    total_population = sum(row["population"] for row in output_rows)
    if total_population != sum(population_by_id.values()):
        raise SystemExit("National age-structure total does not reconcile with the population series.")

    metadata = {
        "datasetId": "statbel-population-age-structure-2026",
        "title": "Population by place of residence, nationality, marital status, age and sex",
        "publisher": "Statbel (Directorate-General Statistics - Statistics Belgium)",
        "sourcePage": SOURCE_PAGE,
        "sourceFile": SOURCE_FILE,
        "license": "Statbel Open Data; free reuse subject to the source's terms and attribution.",
        "attribution": ATTRIBUTION,
        "referenceDate": "2026-01-01",
        "geography": "565 Belgian municipalities, 2025 REFNIS nomenclature",
        "retrievedAt": datetime.now(timezone.utc).isoformat(),
        "recordCount": len(output_rows),
        "sourceRowCount": len(rows),
        "municipalityRowCount": included_rows,
        "ignoredAggregateRowCount": ignored_aggregate_rows,
        "ageCodes": age_values,
        "sexCodes": sorted(sex_codes),
        "populationTotal": total_population,
        "method": (
            "For each current municipality, sum Statbel counts across all nationality and marital-status "
            "categories by sex and single year of age. The median is the mean of the two central completed "
            "ages for even population totals, or the central completed age for odd totals. Municipal totals "
            "must reconcile exactly with Statbel's official 1 January 2026 municipality population series."
        ),
    }
    result = {"metadata": metadata, "ages": age_values, "municipalities": output_rows}
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )

    preview = {
        "sourcePage": SOURCE_PAGE,
        "sourceFile": SOURCE_FILE,
        "finalUrl": final_url,
        "archiveBytes": archive_bytes,
        "selectedTable": "TF_SOC_POP_STRUCT_2026.txt",
        "delimiter": "|",
        "columns": headers,
        "sourceRowCount": len(rows),
        "includedMunicipalityRows": included_rows,
        "ignoredAggregateRows": ignored_aggregate_rows,
        "municipalityCount": len(output_rows),
        "ageCodes": age_values,
        "sexCodes": sorted(sex_codes),
        "populationTotal": total_population,
        "reconcilesToPopulationSeries": True,
        "sampleMunicipalities": output_rows[:5],
    }
    PREVIEW_PATH.parent.mkdir(parents=True, exist_ok=True)
    PREVIEW_PATH.write_text(
        json.dumps(preview, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Rows in source: {len(rows):,}; municipal rows: {included_rows:,}; aggregate rows ignored: {ignored_aggregate_rows:,}")
    print(f"Age codes: {age_values}; sex codes: {sorted(sex_codes)}")
    print(f"Validated {len(output_rows)} municipalities; population total: {total_population:,}")
    print(f"Output: {OUTPUT_PATH.relative_to(ROOT)} ({OUTPUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
