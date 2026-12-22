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
PREVIEW_ROWS = 14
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

def inspect_sheet(ws) -> dict[str, Any]:
    preview = []
    top_rows = list(ws.iter_rows(min_row=1, max_row=min(PREVIEW_ROWS, ws.max_row or PREVIEW_ROWS),
                                 max_col=min(PREVIEW_COLUMNS, ws.max_column or PREVIEW_COLUMNS),
                                 values_only=True))
    for index, row in enumerate(top_rows, start=1):
        preview.append({"row": index, "values": [json_value(value) for value in row]})

    code_header = find_code_header(top_rows)
    coverage = None
    if code_header:
        header_row, code_column = code_header
        codes = []
        data_rows = 0
        numeric_stats: dict[int, dict[str, Any]] = {}
        for row in ws.iter_rows(min_row=header_row + 2, values_only=True):
            code = municipality_code(row[code_column] if len(row) > code_column else None)
            if not code:
                continue
            data_rows += 1
            codes.append(code)
            for column_index, value in enumerate(row):
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    stat = numeric_stats.setdefault(column_index, {"numeric": 0, "min": value, "max": value})
                    stat["numeric"] += 1
                    stat["min"] = min(stat["min"], value)
                    stat["max"] = max(stat["max"], value)
        counts = Counter(codes)
        unique_codes = set(counts)
        header_values = list(next(ws.iter_rows(min_row=header_row + 1, max_row=header_row + 1, values_only=True)))
        numeric_columns = []
        for column_index, stat in sorted(numeric_stats.items()):
            header = header_values[column_index] if column_index < len(header_values) else None
            numeric_columns.append({
                "index": column_index + 1,
                "header": json_value(header),
                **stat,
            })
        coverage = {
            "headerRow": header_row + 1,
            "codeColumn": code_column + 1,
            "codeHeader": json_value(header_values[code_column] if code_column < len(header_values) else None),
            "municipalityRows": data_rows,
            "uniqueMunicipalityCodes": len(unique_codes),
            "matchedCurrentCodes": len(unique_codes & CURRENT_CODES),
            "missingCurrentCodes": sorted(CURRENT_CODES - unique_codes),
            "unexpectedCodes": sorted(unique_codes - CURRENT_CODES),
            "duplicateCodes": {code: count for code, count in sorted(counts.items()) if count > 1},
            "numericColumns": numeric_columns[:80],
        }

    return {
        "sheetName": ws.title,
        "maxRow": ws.max_row,
        "maxColumn": ws.max_column,
        "preview": preview,
        "codeCoverage": coverage,
    }

def inspect_xls_sheet(sheet) -> dict[str, Any]:
    preview_rows = [tuple(sheet.row_values(row)) for row in range(min(PREVIEW_ROWS, sheet.nrows))]
    preview = [{"row": index + 1, "values": [json_value(value) for value in row[:PREVIEW_COLUMNS]]}
               for index, row in enumerate(preview_rows)]
    code_header = find_code_header(preview_rows)
    coverage = None
    if code_header:
        header_row, code_column = code_header
        codes = []
        numeric_stats: dict[int, dict[str, Any]] = {}
        for row_index in range(header_row + 1, sheet.nrows):
            row = sheet.row_values(row_index)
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
        header_values = list(preview_rows[header_row])
        coverage = {
            "headerRow": header_row + 1,
            "codeColumn": code_column + 1,
            "codeHeader": json_value(header_values[code_column] if code_column < len(header_values) else None),
            "municipalityRows": len(codes),
            "uniqueMunicipalityCodes": len(unique_codes),
            "matchedCurrentCodes": len(unique_codes & CURRENT_CODES),
            "missingCurrentCodes": sorted(CURRENT_CODES - unique_codes),
            "unexpectedCodes": sorted(unique_codes - CURRENT_CODES),
            "duplicateCodes": {code: count for code, count in sorted(counts.items()) if count > 1},
            "numericColumns": [
                {"index": index + 1, "header": json_value(header_values[index] if index < len(header_values) else None), **stat}
                for index, stat in sorted(numeric_stats.items())
            ][:80],
        }
    return {
        "sheetName": sheet.name,
        "maxRow": sheet.nrows,
        "maxColumn": sheet.ncols,
        "preview": preview,
        "codeCoverage": coverage,
    }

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
