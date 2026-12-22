#!/usr/bin/env python3
"""Read-only validation of Statbel's Census 2021 municipal commuting matrix.

The probe reconciles the 2021 municipality geography to the current 565
municipalities using Statbel's official 2024/2025 REFNIS merger crosswalk.
It does not modify application data.
"""
from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

import requests
from openpyxl import load_workbook

SOURCE_URL = (
    "https://statbel.fgov.be/sites/default/files/files/documents/"
    "Census2021/T01_BE_LPW_REFNIS_07JAN25_NL.xlsx"
)
CROSSWALK_URL = (
    "https://statbel.fgov.be/sites/default/files/files/opendata/Nuts/"
    "Note%20REFNIS-NUTS%202025-NL.pdf"
)
CURRENT_MUNICIPALITIES = Path("src/data/generated/municipalities.json")
OUT = Path("statbel-commuting-matrix-probe")
OUT.mkdir(exist_ok=True)
WORKBOOK_PATH = OUT / "census-2021-commuting-municipality-matrix.xlsx"
session = requests.Session()
session.headers.update({
    "User-Agent": "BelgiumInsight-Statbel-Census-Commuting-Probe/1.1",
    "Accept": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
})

# Official Statbel REFNIS crosswalk for the 30 municipalities affected by the
# 2 December 2024 / 1 January 2025 mergers. Unchanged codes map to themselves.
OLD_TO_NEW = {
    "11002": "11002", "11007": "11002",
    "23023": "23106", "23024": "23106", "23032": "23106",
    "37012": "37021", "37018": "37021",
    "37007": "37022", "37015": "37022",
    "44012": "44086", "44048": "44086",
    "44034": "44087", "44073": "44087",
    "44040": "44088", "44043": "44088",
    "46014": "46029", "44045": "46029",
    "46003": "46030", "46013": "46030", "11056": "46030",
    "71069": "71071", "71057": "71071",
    "71022": "71072", "73040": "71072",
    "73006": "73110", "73032": "73110",
    "73009": "73111", "73083": "73111",
    "82003": "82039", "82005": "82039",
}
SPECIAL_AGGREGATE_CODES = {"20001", "20002"}  # Brabant province totals in source


def nis_code(value: Any) -> str | None:
    if value is None:
        return None
    candidate = str(value).strip()
    return candidate if re.fullmatch(r"\d{5}", candidate) else None


def is_municipality(code: str | None, label: Any) -> bool:
    if not code or code.endswith("000") or code in SPECIAL_AGGREGATE_CODES:
        return False
    return "totaal" not in str(label or "").casefold()


def number(value: Any, context: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Expected numeric value at {context}; got {value!r}")
    if int(value) != value:
        raise ValueError(f"Expected integer count at {context}; got {value!r}")
    return int(value)


response = session.get(SOURCE_URL, timeout=120)
response.raise_for_status()
WORKBOOK_PATH.write_bytes(response.content)
if not response.content.startswith(b"PK"):
    raise RuntimeError("Statbel did not return an XLSX workbook")

if not CURRENT_MUNICIPALITIES.exists():
    raise FileNotFoundError(CURRENT_MUNICIPALITIES)
current_municipalities = json.loads(CURRENT_MUNICIPALITIES.read_text(encoding="utf-8"))
current_by_code = {str(item["id"]): item for item in current_municipalities}
current_codes = set(current_by_code)

workbook = load_workbook(WORKBOOK_PATH, read_only=True, data_only=True)
if len(workbook.worksheets) != 1:
    raise ValueError(f"Expected one worksheet, got {workbook.sheetnames}")
worksheet = workbook.active
rows = list(worksheet.iter_rows(values_only=True))
workbook.close()

# Excel row 6 contains workplace REFNIS codes; row 7 contains labels.
destination_columns: dict[str, int] = {}
for column_index, code_value in enumerate(rows[5], start=0):
    code = nis_code(code_value)
    label = rows[6][column_index] if column_index < len(rows[6]) else None
    if is_municipality(code, label):
        if code in destination_columns:
            raise ValueError(f"Duplicate municipality workplace code {code}")
        destination_columns[code] = column_index

# Excel row 8 contains row headings; data begin on Excel row 9.
origin_rows: dict[str, int] = {}
for row_index, row in enumerate(rows[8:], start=8):
    code = nis_code(row[0] if row else None)
    label = row[1] if len(row) > 1 else None
    if is_municipality(code, label):
        if code in origin_rows:
            raise ValueError(f"Duplicate municipality residence code {code}")
        origin_rows[code] = row_index

old_codes = set(origin_rows)
if old_codes != set(destination_columns):
    raise ValueError(
        "Residence/workplace municipality code sets differ: "
        f"residence-only={sorted(old_codes - set(destination_columns))[:10]}, "
        f"workplace-only={sorted(set(destination_columns) - old_codes)[:10]}"
    )
if len(old_codes) != 581:
    raise ValueError(f"Expected 581 municipalities in Census 2021, got {len(old_codes)}")

# The top-level Belgium row contains total workers by workplace municipality.
belgium_row = next(
    row for row in rows[8:]
    if row and str(row[0]).strip() == "01000"
)
if len(OLD_TO_NEW) != 30:
    raise ValueError(f"Crosswalk should cover 30 old codes, got {len(OLD_TO_NEW)}")

old_to_current = {code: OLD_TO_NEW.get(code, code) for code in old_codes}
target_codes = set(old_to_current.values())
if len(target_codes) != 565:
    raise ValueError(f"Crosswalk should produce 565 municipalities, got {len(target_codes)}")
if target_codes != current_codes:
    raise ValueError(
        "Crosswalk targets do not match current municipality catalogue: "
        f"source-only={sorted(target_codes - current_codes)[:20]}, "
        f"catalogue-only={sorted(current_codes - target_codes)[:20]}"
    )

# Validate that all published municipal workplace totals reconcile exactly to
# the sum of residence-municipality flows in the matrix.
destination_reconciliation = []
for destination_code, column_index in destination_columns.items():
    origin_sum = sum(
        number(rows[row_index][column_index], f"{origin_code}->{destination_code}")
        for origin_code, row_index in origin_rows.items()
    )
    published_total = number(
        belgium_row[column_index], f"Belgium workplace total {destination_code}"
    )
    destination_reconciliation.append({
        "code": destination_code,
        "origin_sum": origin_sum,
        "published_total": published_total,
        "difference": published_total - origin_sum,
    })

# Aggregate the full 581 x 581 origin/destination matrix to the current 565
# municipality geography. Many-to-one aggregation is valid for these counts.
workplace_totals: dict[str, int] = defaultdict(int)
resident_totals: dict[str, int] = defaultdict(int)
local_workers: dict[str, int] = defaultdict(int)
unallocated_workplace_by_residence: dict[str, int] = defaultdict(int)
aggregated_flows: dict[tuple[str, str], int] = defaultdict(int)
matrix_sum = 0

for old_origin, row_index in origin_rows.items():
    row = rows[row_index]
    new_origin = old_to_current[old_origin]
    resident_total = number(row[2], f"resident total {old_origin}")
    workplace_in_belgium = number(row[3], f"workplace in Belgium {old_origin}")
    resident_totals[new_origin] += resident_total

    municipal_destination_sum = 0
    for old_destination, column_index in destination_columns.items():
        value = number(row[column_index], f"{old_origin}->{old_destination}")
        new_destination = old_to_current[old_destination]
        aggregated_flows[(new_origin, new_destination)] += value
        municipal_destination_sum += value
        matrix_sum += value

    unallocated = workplace_in_belgium - municipal_destination_sum
    if unallocated < 0:
        raise ValueError(
            f"Municipal workplace cells exceed Belgium workplace total for {old_origin}"
        )
    unallocated_workplace_by_residence[new_origin] += unallocated

for old_destination, column_index in destination_columns.items():
    new_destination = old_to_current[old_destination]
    workplace_totals[new_destination] += number(
        belgium_row[column_index], f"workplace total {old_destination}"
    )

for (origin, destination), value in aggregated_flows.items():
    if origin == destination:
        local_workers[origin] += value

if len(aggregated_flows) != 565 * 565:
    raise ValueError(
        f"Expected a complete 565x565 matrix, got {len(aggregated_flows)} cells"
    )
if sum(aggregated_flows.values()) != matrix_sum:
    raise ValueError("Matrix sum changed during geographic aggregation")

destination_failures = [
    item for item in destination_reconciliation if item["difference"] != 0
]
if destination_failures:
    raise ValueError(
        f"{len(destination_failures)} workplace municipality totals do not reconcile"
    )

municipal_results = []
for code, municipality in sorted(current_by_code.items()):
    residents = resident_totals[code]
    workplace = workplace_totals[code]
    local = local_workers[code]
    balance = workplace - residents
    municipal_results.append({
        "nis_code": code,
        "municipality": municipality["name"],
        "census_reference_year": 2021,
        "employed_residents": residents,
        "workers_at_workplace": workplace,
        "residents_working_in_same_current_municipality": local,
        "net_commuting_balance": balance,
        "share_of_workplace_workers_living_locally_percent": (
            round(local / workplace * 100, 4) if workplace else None
        ),
        "workplace_known_only_above_municipality_level_or_unknown": (
            unallocated_workplace_by_residence[code]
        ),
    })

by_code = {item["nis_code"]: item for item in municipal_results}
def source_2021_balance(code: str) -> int:
    source_row = rows[origin_rows[code]]
    source_column = destination_columns[code]
    return (
        number(belgium_row[source_column], f"2021 workplace total {code}")
        - number(source_row[2], f"2021 employed residents {code}")
    )


benchmarks = {
    "Brussels_2021_geography": {
        "code": "21004",
        "expected_balance_from_Statbel_article": 207842,
        "actual_source_2021_balance": source_2021_balance("21004"),
        "current_565_geography": by_code["21004"],
    },
    "Antwerp_2021_geography_before_Borsbeek_merger": {
        "code": "11002",
        "expected_balance_from_Statbel_article": 69746,
        "actual_source_2021_balance": source_2021_balance("11002"),
        "current_565_geography_after_Borsbeek_merger": by_code["11002"],
    },
    "Leuven_2021_geography": {
        "code": "24062",
        "expected_local_workplace_share_percent_from_Statbel_article": 30.8,
        "actual_source_2021_local_workplace_share_percent": round(
            number(belgium_row[destination_columns["24062"]], "Leuven workplace total")
            and number(rows[origin_rows["24062"]][destination_columns["24062"]], "Leuven local workers")
            / number(belgium_row[destination_columns["24062"]], "Leuven workplace total") * 100,
            4
        ),
        "current_565_geography": by_code["24062"],
    },
}
if source_2021_balance("21004") != 207842:
    raise ValueError("Brussels 2021 commuting-balance benchmark does not match Statbel")
if source_2021_balance("11002") != 69746:
    raise ValueError("Antwerp 2021 pre-merger commuting-balance benchmark does not match Statbel")
if round(
    number(rows[origin_rows["24062"]][destination_columns["24062"]], "Leuven local workers")
    / number(belgium_row[destination_columns["24062"]], "Leuven workplace total") * 100,
    1,
) != 30.8:
    raise ValueError("Leuven 2021 local-workplace-share benchmark does not match Statbel")

csv_path = OUT / "municipal-commuting-indicators-2021-2025-geography.csv"
with csv_path.open("w", newline="", encoding="utf-8") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(municipal_results[0]))
    writer.writeheader()
    writer.writerows(municipal_results)

report = {
    "publisher": "Statbel",
    "dataset": "Census - Werkende bevolking naar verblijfplaats en gemeente van tewerkstelling",
    "source_url": SOURCE_URL,
    "crosswalk_url": CROSSWALK_URL,
    "current_municipality_catalogue": str(CURRENT_MUNICIPALITIES),
    "download": {
        "status": response.status_code,
        "content_type": response.headers.get("content-type"),
        "bytes": len(response.content),
    },
    "workbook": {
        "sheet_names": [worksheet.title],
        "rows": len(rows),
        "columns": len(rows[5]),
        "old_municipality_count": len(old_codes),
        "current_municipality_count": len(target_codes),
        "crosswalk_old_codes_explicitly_mapped": len(OLD_TO_NEW),
        "matrix_cells_before_aggregation": len(old_codes) ** 2,
        "matrix_cells_after_aggregation": len(target_codes) ** 2,
        "matrix_sum_before_aggregation": matrix_sum,
        "matrix_sum_after_aggregation": sum(aggregated_flows.values()),
        "destination_total_reconciliations": len(destination_reconciliation),
        "destination_total_reconciliation_failures": len(destination_failures),
        "residence_rows_with_workplace_only_known_above_municipality_or_unknown": sum(
            value > 0 for value in unallocated_workplace_by_residence.values()
        ),
        "total_workplace_in_belgium_not_assigned_to_a_municipality": sum(
            unallocated_workplace_by_residence.values()
        ),
    },
    "benchmarks": benchmarks,
    "limitations": [
        "Census 2021 is a single snapshot, not an annual time series.",
        "The source uses the 581-municipality geography applicable on 1 January 2021.",
        "The official Statbel REFNIS merger crosswalk maps 30 old municipality codes to 14 current codes; unchanged codes map to themselves.",
        "Some employed residents have a workplace known only at province/region level or not known within Belgium. They are retained as an explicit residual and are not allocated to a municipality.",
        "The net commuting balance is workplace total minus employed residents, matching the published Statbel municipality balances. Benchmarks are checked on 2021 boundaries before the 2025 merger aggregation; Antwerp's published 2021 balance must not be compared with the post-merger Antwerp total. Retain the source's unknown-workplace caveat.",
        "This is a source probe only. No application import or UI change is approved by this result.",
    ],
    "validation": {
        "581_source_municipalities": len(old_codes) == 581,
        "565_current_municipalities": len(target_codes) == 565,
        "crosswalk_matches_current_catalogue": target_codes == current_codes,
        "complete_565_by_565_matrix": len(aggregated_flows) == 565 * 565,
        "all_581_destination_totals_reconcile": len(destination_failures) == 0,
        "matrix_sum_preserved_after_aggregation": (
            sum(aggregated_flows.values()) == matrix_sum
        ),
        "published_Brussels_balance_matches": (
            by_code["21004"]["net_commuting_balance"] == 207842
        ),
        "published_Antwerp_2021_pre_merger_balance_matches": (
            source_2021_balance("11002") == 69746
        ),
        "published_Leuven_local_share_matches": (
            round(by_code["24062"]["share_of_workplace_workers_living_locally_percent"], 1)
            == 30.8
        ),
    },
    "output_csv": str(csv_path),
}
(OUT / "report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(report, ensure_ascii=False, indent=2))
