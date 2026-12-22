#!/usr/bin/env python3
"""Probe Statbel municipal agriculture Tab B2 workbooks and comparison tables."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
import urllib.error
import urllib.request
from collections import Counter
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
PAGE_URL = "https://statbel.fgov.be/de/themen/landwirtschaft-fischerei/landwirtschafts-und-gartenbaubetriebe"
CURRENT_CODES = {
    str(item["id"]).zfill(5)
    for item in json.loads((ROOT / "src/data/generated/municipalities.json").read_text(encoding="utf-8"))
}
YEARS = list(range(2015, 2026))
PREVIEW_ROWS = 30
PREVIEW_COLUMNS = 24

def normalise(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or "").strip().casefold())
    return "".join(char for char in text if char.isalnum())

def json_value(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)

def municipality_code(value: Any) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    if not text.isdigit() or len(text) > 5:
        return None
    code = text.zfill(5)
    return code if len(code) == 5 else None

def download(url: str, filename: str) -> dict[str, Any]:
    TMP.mkdir(parents=True, exist_ok=True)
    path = TMP / filename
    request = urllib.request.Request(url, headers={
        "User-Agent": "Belgium-Data-Atlas-Statbel-Agriculture-Probe/1.0",
        "Accept": "*/*",
    })
    try:
        with urllib.request.urlopen(request, timeout=180) as response, path.open("wb") as output:
            output.write(response.read())
        if path.stat().st_size < 1000:
            return {"url": url, "status": "unexpected-small-file", "sizeBytes": path.stat().st_size}
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return {"url": url, "status": "downloaded", "path": str(path), "sizeBytes": path.stat().st_size, "sha256": digest}
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as error:
        return {"url": url, "status": "download-failed", "error": str(error)}

def find_code_header(rows: list[tuple[Any, ...]]) -> tuple[int, int] | None:
    for row_index, row in enumerate(rows[:30]):
        for column_index, value in enumerate(row):
            token = normalise(value)
            if "refnis" in token or token in {"nis", "niscode", "codenis", "codeins", "inscode", "nisnummer", "gemeentecode"}:
                return row_index, column_index
            if "nis" in token and "code" in token:
                return row_index, column_index
    return None

def find_code_column_by_values(rows: list[tuple[Any, ...]]) -> int | None:
    width = max((len(row) for row in rows), default=0)
    counts = [set() for _ in range(width)]
    for row in rows:
        for column_index, value in enumerate(row):
            code = municipality_code(value)
            if code in CURRENT_CODES:
                counts[column_index].add(code)
    candidates = [(len(values), column_index) for column_index, values in enumerate(counts)]
    best_count, best_column = max(candidates, default=(0, 0))
    return best_column if best_count >= 100 else None

def find_variable_code_row(rows: list[tuple[Any, ...]]) -> tuple[int, list[dict[str, Any]]] | None:
    pattern = re.compile(r"^[A-Z]\d{6}$")
    best_index = None
    best_codes: list[dict[str, Any]] = []
    for row_index, row in enumerate(rows[:30]):
        codes = [
            {"column": column_index + 1, "code": str(value).strip()}
            for column_index, value in enumerate(row)
            if pattern.fullmatch(str(value).strip())
        ]
        if len(codes) > len(best_codes):
            best_index, best_codes = row_index, codes
    return (best_index, best_codes) if len(best_codes) >= 5 else None

def extract_variable_catalogue(rows: list[tuple[Any, ...]], sheet_name: str) -> list[dict[str, str]]:
    if "gereduceerde" not in normalise(sheet_name) and "reduced" not in normalise(sheet_name):
        return []
    pattern = re.compile(r"^[A-Z]\d{6}$")
    catalogue = []
    for row in rows:
        if not row:
            continue
        code = str(row[0] or "").strip()
        if not pattern.fullmatch(code):
            continue
        label = next((str(value).strip() for value in row[2:] if value is not None and str(value).strip()), None)
        if not label and len(row) > 1 and row[1] is not None:
            label = str(row[1]).strip()
        catalogue.append({"code": code, "label": label or ""})
    return catalogue

def inspect_rows(sheet_name: str, max_row: int, max_column: int, rows: list[tuple[Any, ...]]) -> dict[str, Any]:
    preview_rows = [tuple(row) for row in rows[:PREVIEW_ROWS]]
    preview = [
        {"row": index + 1, "values": [json_value(value) for value in row[:PREVIEW_COLUMNS]]}
        for index, row in enumerate(preview_rows)
    ]

    code_header = find_code_header(preview_rows)
    code_column = code_header[1] if code_header else find_code_column_by_values(rows)
    detection_method = "header" if code_header else "value-match" if code_column is not None else None
    data_start = code_header[0] + 1 if code_header else 0

    variable_row = find_variable_code_row(preview_rows)
    variable_row_index = variable_row[0] if variable_row else None
    variable_codes_used = variable_row[1] if variable_row else []
    variable_header_values = preview_rows[variable_row_index] if variable_row_index is not None else ()

    coverage = None
    if code_column is not None:
        codes = []
        numeric_stats: dict[int, dict[str, Any]] = {}
        for row in rows[data_start:]:
            code = municipality_code(row[code_column] if len(row) > code_column else None)
            if not code:
                continue
            codes.append(code)
            for column_index, value in enumerate(row):
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    stat = numeric_stats.setdefault(column_index, {"numeric": 0, "min": value, "max": value})
                    stat["numeric"] += 1
                    stat["min"] = min(stat["min"], value)
                    stat["max"] = max(stat["max"], value)
        counts = Counter(codes)
        unique_codes = set(counts)
        numeric_columns = []
        for column_index, stat in sorted(numeric_stats.items()):
            header = variable_header_values[column_index] if column_index < len(variable_header_values) else None
            numeric_columns.append({"index": column_index + 1, "header": json_value(header), **stat})
        coverage = {
            "detectionMethod": detection_method,
            "headerRow": code_header[0] + 1 if code_header else None,
            "codeColumn": code_column + 1,
            "codeHeader": json_value(preview_rows[code_header[0]][code_column]) if code_header else None,
            "municipalityRows": len(codes),
            "uniqueCodes": len(unique_codes),
            "matchedCurrentCodes": len(unique_codes & CURRENT_CODES),
            "missingCurrentCodes": sorted(CURRENT_CODES - unique_codes),
            "unexpectedCodes": sorted(unique_codes - CURRENT_CODES),
            "duplicateCodes": {code: count for code, count in sorted(counts.items()) if count > 1},
            "numericColumns": numeric_columns[:80],
        }

    return {
        "sheetName": sheet_name,
        "maxRow": max_row,
        "maxColumn": max_column,
        "preview": preview,
        "codeCoverage": coverage,
        "variableCodeRow": variable_row_index + 1 if variable_row_index is not None else None,
        "variableCodesUsed": variable_codes_used,
        "variableCatalogue": extract_variable_catalogue(rows, sheet_name),
    }

def inspect_sheet(ws) -> dict[str, Any]:
    rows = [tuple(row) for row in ws.iter_rows(values_only=True)]
    return inspect_rows(ws.title, ws.max_row, ws.max_column, rows)

def inspect_xls_sheet(sheet) -> dict[str, Any]:
    rows = [tuple(sheet.row_values(row)) for row in range(sheet.nrows)]
    return inspect_rows(sheet.name, sheet.nrows, sheet.ncols, rows)

def inspect_workbook(file_info: dict[str, Any]) -> dict[str, Any]:
    if file_info.get("status") != "downloaded":
        return file_info
    path = Path(file_info["path"])
    try:
        if path.suffix.lower() == ".xls":
            import xlrd
            wb = xlrd.open_workbook(str(path), on_demand=True)
            sheets = [inspect_xls_sheet(sheet) for sheet in wb.sheets()]
            properties = {"format": "xls"}
            sheet_names = wb.sheet_names()
            wb.release_resources()
        else:
            wb = load_workbook(path, read_only=True, data_only=True)
            properties = {
                "title": wb.properties.title,
                "subject": wb.properties.subject,
                "creator": wb.properties.creator,
                "created": json_value(wb.properties.created),
                "modified": json_value(wb.properties.modified),
                "format": "xlsx",
            }
            sheets = [inspect_sheet(ws) for ws in wb.worksheets]
            sheet_names = wb.sheetnames
            wb.close()
        catalogue = {
            entry["code"]: entry["label"]
            for sheet in sheets
            for entry in sheet.get("variableCatalogue", [])
        }
        used_codes = [
            {"code": entry["code"], "column": entry["column"], "label": catalogue.get(entry["code"], "")}
            for sheet in sheets
            for entry in sheet.get("variableCodesUsed", [])
        ]
        best_coverage = max(
            (sheet.get("codeCoverage") for sheet in sheets if sheet.get("codeCoverage")),
            key=lambda item: item["matchedCurrentCodes"],
            default=None,
        )
        return {
            **{key: value for key, value in file_info.items() if key != "path"},
            "workbookProperties": properties,
            "sheetNames": sheet_names,
            "sheets": sheets,
            "bestMunicipalCoverage": best_coverage,
            "variableCatalogueUsed": used_codes,
            "variableCatalogueCount": len(catalogue),
        }
    except Exception as error:
        return {**{key: value for key, value in file_info.items() if key != "path"}, "inspectionError": repr(error)}

def main() -> None:
    if len(CURRENT_CODES) != 565:
        raise RuntimeError(f"Expected 565 current municipality codes, found {len(CURRENT_CODES)}")

    files = []
    for year in YEARS:
        extension = "xls" if year <= 2017 else "xlsx"
        filename = f"DBREF-L05-{year}-TAB-B-2-NL.{extension}"
        files.append(inspect_workbook(download(BASE + filename, filename)))

    comparison_files = []
    for filename in (
        "DBREF-L05-2025-TAB-A-NL.xlsx",
        "DBREF-L05-2025-TAB-B-1-NL.xlsx",
    ):
        comparison_files.append(inspect_workbook(download(BASE + filename, filename)))

    # Keep the year explicit in each workbook record before calculating the summary.
    for year, item in zip(YEARS, files):
        item["year"] = year

    report = {
        "probe": "Statbel agriculture Tab B2 municipal coverage and schema",
        "sourcePageUrl": PAGE_URL,
        "sourceBaseUrl": BASE,
        "retrievedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "currentMunicipalityCount": len(CURRENT_CODES),
        "yearsProbed": YEARS,
        "municipalTabB2": files,
        "comparisonTabAAndB1": comparison_files,
        "summary": {
            "downloadedB2Workbooks": sum(item.get("status") == "downloaded" for item in files),
            "yearsWithFullCurrentMunicipalityCoverage": [
                item.get("year")
                for item in files
                if item.get("bestMunicipalCoverage")
                and item["bestMunicipalCoverage"]["matchedCurrentCodes"] == 565
                and not item["bestMunicipalCoverage"]["missingCurrentCodes"]
                and not item["bestMunicipalCoverage"]["unexpectedCodes"]
            ],
        },
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    print(f"Probe report written to {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} bytes)")

if __name__ == "__main__":
    main()
