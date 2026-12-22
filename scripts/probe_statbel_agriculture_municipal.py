#!/usr/bin/env python3
"""Validate Statbel municipal agriculture tables against current REFNIS geography."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/statbel-agriculture-municipal-probe.json"
TMP = Path("/tmp/statbel-agriculture-probe")
BASE = (
    "https://statbel.fgov.be/sites/default/files/files/documents/"
    "landbouw/8.1%20Land-%20en%20tuinbouwbedrijven/"
)
PAGE_URL = "https://statbel.fgov.be/nl/themas/landbouw-visserij/land-en-tuinbouwbedrijven"
YEARS = list(range(2015, 2026))
VARIABLE_PATTERN = re.compile(r"^[A-Z]\d{6}$")
KEY_VARIABLES = ("H010000", "C000001", "A100000", "A200000", "A600000")

# Same official 2019 and 2025 REFNIS change crosswalk as the validated
# Statbel population importer. Historical values are summed only when all
# predecessor municipalities have a published numeric value.
MAP_2018_TO_2019: dict[str, str] = {}
MERGERS_2019 = {
    "45068": ["45017", "45057"],
    "44085": ["44072", "44080", "44036"],
    "72042": ["72040", "71047"],
    "72043": ["72025", "72029"],
    "12041": ["12030", "12034"],
    "44083": ["44011", "44049"],
    "44084": ["44001", "44029"],
}
for new_code, old_codes in MERGERS_2019.items():
    for old_code in old_codes:
        MAP_2018_TO_2019[old_code] = new_code
MAP_2018_TO_2019.update({
    "55022": "58001", "56011": "58002", "56085": "58003",
    "56087": "58004", "52063": "55085", "52043": "55086",
    "55010": "51067", "55039": "51068", "55023": "51069",
    "54007": "57096", "54010": "57097",
})
MAP_2019_TO_2025: dict[str, str] = {}
MERGERS_2025 = {
    "11002": ["11002", "11007"],
    "23106": ["23023", "23024", "23032"],
    "37021": ["37012", "37018"],
    "37022": ["37007", "37015"],
    "44086": ["44012", "44048"],
    "44087": ["44034", "44073"],
    "44088": ["44040", "44043"],
    "46029": ["46014", "44045"],
    "46030": ["46003", "46013", "11056"],
    "71071": ["71069", "71057"],
    "71072": ["71022", "73040"],
    "73110": ["73006", "73032"],
    "73111": ["73009", "73083"],
    "82039": ["82003", "82005"],
}
for new_code, old_codes in MERGERS_2025.items():
    for old_code in old_codes:
        MAP_2019_TO_2025[old_code] = new_code

def normalise(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or "").strip().casefold())
    return "".join(char for char in text if char.isalnum())

def as_code(value: Any) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text.zfill(5) if text.isdigit() and len(text) <= 5 else None

def current_code(source_code: str, year: int) -> str:
    code = source_code
    if year <= 2018:
        code = MAP_2018_TO_2019.get(code, code)
        code = MAP_2019_TO_2025.get(code, code)
    elif year <= 2024:
        code = MAP_2019_TO_2025.get(code, code)
    return code

def as_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text or text in {"-", " -", ":", " :", "…"}:
        return None
    text = text.replace(" ", "")
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".") if text.rfind(",") > text.rfind(".") else text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None

def download(url: str, filename: str) -> Path:
    TMP.mkdir(parents=True, exist_ok=True)
    path = TMP / filename
    request = urllib.request.Request(url, headers={
        "User-Agent": "Belgium-Data-Atlas-Statbel-Agriculture-Probe/2.0",
        "Accept": "*/*",
    })
    with urllib.request.urlopen(request, timeout=180) as response, path.open("wb") as output:
        output.write(response.read())
    if path.stat().st_size < 1000:
        raise RuntimeError(f"Unexpectedly small workbook: {filename}")
    return path

def read_workbook(path: Path) -> tuple[list[tuple[Any, ...]], dict[str, str]]:
    if path.suffix.lower() == ".xls":
        import xlrd
        wb = xlrd.open_workbook(str(path), on_demand=True)
        main = next(s for s in wb.sheets() if "TAB-B-2" in s.name)
        rows = [tuple(main.row_values(i)) for i in range(main.nrows)]
        labels = {}
        reduced = next((s for s in wb.sheets() if "gereduceerde" in normalise(s.name)), None)
        if reduced:
            for i in range(reduced.nrows):
                row = reduced.row_values(i)
                code = str(row[0]).strip() if row else ""
                if VARIABLE_PATTERN.fullmatch(code):
                    labels[code] = next((str(v).strip() for v in row[2:] if v not in (None, "")), "")
        wb.release_resources()
        return rows, labels
    wb = load_workbook(path, read_only=True, data_only=True)
    main = next(ws for ws in wb.worksheets if "TAB-B-2" in ws.title)
    rows = [tuple(row) for row in main.iter_rows(values_only=True)]
    labels = {}
    reduced = next((ws for ws in wb.worksheets if "gereduceerde" in normalise(ws.title)), None)
    if reduced:
        for row in reduced.iter_rows(values_only=True):
            code = str(row[0] or "").strip() if row else ""
            if VARIABLE_PATTERN.fullmatch(code):
                labels[code] = next((str(v).strip() for v in row[2:] if v not in (None, "")), "")
    wb.close()
    return rows, labels

def inspect_year(year: int, current_codes: set[str], municipality_meta: dict[str, dict[str, str]]) -> dict[str, Any]:
    extension = "xls" if year <= 2017 else "xlsx"
    filename = f"DBREF-L05-{year}-TAB-B-2-NL.{extension}"
    url = BASE + filename
    path = download(url, filename)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    rows, labels = read_workbook(path)

    header_index = None
    variable_columns: dict[int, str] = {}
    for row_index, row in enumerate(rows[:30]):
        found = {i: str(value).strip() for i, value in enumerate(row) if VARIABLE_PATTERN.fullmatch(str(value).strip())}
        if len(found) >= 10:
            header_index, variable_columns = row_index, found
            break
    if header_index is None:
        raise RuntimeError(f"{year}: could not find variable-code header row")

    source_rows: dict[str, dict[str, float | None]] = {}
    source_names: dict[str, str] = {}
    for row in rows[header_index + 1:]:
        source_code = as_code(row[0] if row else None)
        if not source_code:
            continue
        if source_code == "99999":
            continue
        target = current_code(source_code, year)
        if target not in current_codes:
            raise RuntimeError(f"{year}: unexpected source municipality {source_code} -> {target}")
        if source_code in source_rows:
            raise RuntimeError(f"{year}: duplicate source municipality code {source_code}")
        source_names[source_code] = str(row[1] or "").strip() if len(row) > 1 else ""
        source_rows[source_code] = {
            variable: as_number(row[column] if len(row) > column else None)
            for column, variable in variable_columns.items()
        }

    grouped: dict[str, list[dict[str, float | None]]] = defaultdict(list)
    for source_code, values in source_rows.items():
        grouped[current_code(source_code, year)].append(values)
    missing_targets = sorted(current_codes - set(grouped))
    unexpected_targets = sorted(set(grouped) - current_codes)
    if missing_targets or unexpected_targets or len(grouped) != len(current_codes):
        raise RuntimeError(
            f"{year}: REFNIS crosswalk did not resolve exactly 565 municipalities; "
            f"missing={missing_targets[:20]}, unexpected={unexpected_targets[:20]}"
        )

    aggregate: dict[str, dict[str, float | None]] = {}
    for target, parts in grouped.items():
        aggregate[target] = {}
        for variable in variable_columns.values():
            values = [part.get(variable) for part in parts]
            aggregate[target][variable] = sum(values) if all(value is not None for value in values) else None

    coverage = {}
    for variable in variable_columns.values():
        values = [aggregate[code][variable] for code in current_codes]
        coverage[variable] = {
            "label": labels.get(variable, ""),
            "numericMunicipalities": sum(value is not None for value in values),
            "missingMunicipalities": sum(value is None for value in values),
        }
    return {
        "year": year,
        "url": url,
        "sha256": digest,
        "sourceMunicipalityRows": len(source_rows),
        "currentMunicipalityCoverage": len(aggregate),
        "historicalCodesAggregated": len(source_rows) - len(aggregate),
        "variables": coverage,
        "data": aggregate,
    }

def inspect_tab_a(path: Path) -> tuple[dict[str, dict[str, float | None]], dict[str, int]]:
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = next(ws for ws in wb.worksheets if "TAB-A" in ws.title)
    rows = [tuple(row) for row in ws.iter_rows(values_only=True)]
    geography_columns: dict[str, int] = {}
    for row in rows[:30]:
        for index, value in enumerate(row):
            token = normalise(value)
            if token == "belgie":
                geography_columns["Belgium"] = index
            elif token == "vlaamsgewest":
                geography_columns["Flanders"] = index
            elif token in {"brusselsgewesthoofdstad", "brusselsgewest"}:
                geography_columns["Brussels"] = index
            elif token == "waalsgewest":
                geography_columns["Wallonia"] = index
            elif token.startswith("provincie"):
                province = str(value).strip().replace("Provincie ", "")
                geography_columns["province:" + normalise(province)] = index
    official: dict[str, dict[str, float | None]] = {}
    for row in rows:
        code = str(row[0] or "").strip() if row else ""
        if VARIABLE_PATTERN.fullmatch(code):
            official[code] = {
                geo: as_number(row[column] if len(row) > column else None)
                for geo, column in geography_columns.items()
            }
    wb.close()
    return official, geography_columns

def main() -> None:
    municipalities = json.loads((ROOT / "src/data/generated/municipalities.json").read_text(encoding="utf-8"))
    municipality_meta = {
        str(item["id"]).zfill(5): {
            "name": item["name"],
            "province": str(item.get("province") or ""),
            "region": str(item.get("region") or ""),
        }
        for item in municipalities
    }
    current_codes = set(municipality_meta)
    if len(current_codes) != 565:
        raise RuntimeError(f"Expected 565 current municipality codes, found {len(current_codes)}")

    annual = [inspect_year(year, current_codes, municipality_meta) for year in YEARS]
    current = annual[-1]
    tab_a_path = download(BASE + "DBREF-L05-2025-TAB-A-NL.xlsx", "DBREF-L05-2025-TAB-A-NL.xlsx")
    official, geography_columns = inspect_tab_a(tab_a_path)

    comparisons = []
    for variable in current["variables"]:
        if variable not in official:
            continue
        municipalities_by_code = {
            code: values.get(variable)
            for code, values in current["data"].items()
        }
        for geo in ("Belgium", "Flanders", "Wallonia", "Brussels"):
            members = [
                code for code, meta in municipality_meta.items()
                if geo == "Belgium" or meta["region"] == {
                    "Flanders": "Vlaanderen",
                    "Wallonia": "Wallonië",
                    "Brussels": "Brussel",
                }[geo]
            ]
            values = [municipalities_by_code[code] for code in members]
            official_value = official[variable].get(geo)
            missing_count = sum(value is None for value in values)
            known_sum = sum(value for value in values if value is not None)
            if official_value is None:
                comparisons.append({
                    "variable": variable, "geography": geo,
                    "status": "official-aggregate-unavailable",
                    "missingMunicipalities": missing_count,
                    "knownMunicipalSum": known_sum,
                })
            elif missing_count:
                comparisons.append({
                    "variable": variable, "geography": geo,
                    "status": "incomplete-municipal-values",
                    "missingMunicipalities": missing_count,
                    "knownMunicipalSum": known_sum,
                    "officialValue": official_value,
                    "unaccountedDifference": official_value - known_sum,
                })
            else:
                municipal_sum = sum(values)
                comparisons.append({
                    "variable": variable, "geography": geo,
                    "status": "match" if abs(municipal_sum - official_value) < 0.000001 else "mismatch",
                    "municipalSum": municipal_sum,
                    "officialValue": official_value,
                    "difference": municipal_sum - official_value,
                })

    summary = {
        "downloadedB2Workbooks": len(annual),
        "allYearsMapTo565CurrentMunicipalities": all(item["currentMunicipalityCoverage"] == 565 for item in annual),
        "years": [{
            "year": item["year"],
            "sourceMunicipalityRows": item["sourceMunicipalityRows"],
            "currentMunicipalityCoverage": item["currentMunicipalityCoverage"],
            "historicalCodesAggregated": item["historicalCodesAggregated"],
            "keyVariableCoverage": {
                variable: item["variables"].get(variable)
                for variable in KEY_VARIABLES
            },
        } for item in annual],
        "2025TabAComparisons": {
            "count": len(comparisons),
            "matches": sum(item["status"] == "match" for item in comparisons),
            "mismatches": sum(item["status"] == "mismatch" for item in comparisons),
            "incomplete": sum(item["status"] == "incomplete-municipal-values" for item in comparisons),
            "details": comparisons,
        },
        "tabAAvailableGeographies": sorted(geography_columns),
    }

    report = {
        "probe": "Statbel agriculture Tab B2, historical REFNIS harmonisation and Tab A reconciliation",
        "sourcePageUrl": PAGE_URL,
        "retrievedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "currentMunicipalityCount": 565,
        "annualResults": annual,
        "summary": summary,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Probe report written to {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} bytes)")

if __name__ == "__main__":
    main()
