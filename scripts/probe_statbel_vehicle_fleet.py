#!/usr/bin/env python3
"""Read-only structural probe of Statbel's annual motor-vehicle-fleet workbooks."""
from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import xlrd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/statbel-vehicle-fleet-probe.json"
TMP = Path("/tmp/statbel-vehicle-fleet-probe")
YEARS = list(range(2016, 2027))
BASE_URL = (
    "https://statbel.fgov.be/sites/default/files/files/documents/"
    "mobiliteit/1.1%20Verkeer/1.1.2%20Voertuigenparkallen%20en%20-slachtoffers/"
)
PAGE_URL = "https://statbel.fgov.be/nl/themas/mobiliteit/verkeer/voertuigenpark"
NIS_PATTERN = re.compile(r"^\\d{5}$")


def clean(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def as_nis(value: Any) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    text = str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text.zfill(5) if NIS_PATTERN.fullmatch(text) else None


def download(year: int) -> tuple[Path, dict[str, Any]]:
    TMP.mkdir(parents=True, exist_ok=True)
    filename = f"veh_parc_{year}_nl.xls"
    url = BASE_URL + filename
    path = TMP / filename
    request = urllib.request.Request(url, headers={
        "User-Agent": "Belgium-Data-Atlas-Statbel-Vehicle-Fleet-Probe/1.0",
        "Accept": "*/*",
    })
    with urllib.request.urlopen(request, timeout=180) as response, path.open("wb") as output:
        payload = response.read()
        output.write(payload)
        metadata = {
            "url": url,
            "httpStatus": getattr(response, "status", 200),
            "contentType": response.headers.get("Content-Type"),
            "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    if path.stat().st_size < 1000:
        raise RuntimeError(f"Unexpectedly small Statbel workbook: {filename}")
    return path, metadata


def inspect_sheet(sheet: Any, current_codes: set[str]) -> dict[str, Any]:
    rows = [
        [clean(sheet.cell_value(row, col)) for col in range(sheet.ncols)]
        for row in range(sheet.nrows)
    ]
    code_columns = []
    for col in range(sheet.ncols):
        codes = sorted({code for row in rows if (code := as_nis(row[col] if col < len(row) else None))})
        if len(codes) >= 20:
            code_columns.append({
                "columnIndex": col,
                "headerPreview": [clean(rows[r][col]) for r in range(min(12, len(rows)))],
                "uniqueNisCodes": len(codes),
                "matchedCurrentMunicipalities": len(set(codes) & current_codes),
                "missingCurrentMunicipalities": sorted(current_codes - set(codes)),
                "unexpectedCodes": sorted(set(codes) - current_codes),
            })
    nonempty_preview = []
    for index, row in enumerate(rows[:45]):
        if any(value not in (None, "") for value in row):
            nonempty_preview.append({"row": index + 1, "values": row[:35]})
    return {
        "sheetName": sheet.name,
        "rows": sheet.nrows,
        "columns": sheet.ncols,
        "candidateNisColumns": code_columns,
        "preview": nonempty_preview,
    }


def main() -> None:
    municipalities = json.loads(
        (ROOT / "src/data/generated/municipalities.json").read_text(encoding="utf-8")
    )
    current_codes = {str(item["id"]).zfill(5) for item in municipalities}
    if len(current_codes) != 565:
        raise RuntimeError(f"Expected 565 current municipality codes, found {len(current_codes)}")

    results = []
    for year in YEARS:
        try:
            path, metadata = download(year)
            workbook = xlrd.open_workbook(str(path), on_demand=True)
            sheets = [inspect_sheet(sheet, current_codes) for sheet in workbook.sheets()]
            workbook.release_resources()
            results.append({
                "year": year,
                "status": "downloaded",
                "file": path.name,
                **metadata,
                "sheetCount": len(sheets),
                "sheets": sheets,
            })
        except Exception as exc:
            results.append({
                "year": year,
                "status": "failed",
                "error": repr(exc),
            })

    summary = {
        "yearsRequested": YEARS,
        "yearsDownloaded": sum(item["status"] == "downloaded" for item in results),
        "currentMunicipalityCount": len(current_codes),
        "sheetsWithMunicipalNisColumn": sum(
            bool(sheet["candidateNisColumns"])
            for item in results if item["status"] == "downloaded"
            for sheet in item["sheets"]
        ),
        "yearsWithFull565MunicipalityCoverage": [
            item["year"]
            for item in results if item["status"] == "downloaded"
            if any(
                any(col["matchedCurrentMunicipalities"] == 565 for col in sheet["candidateNisColumns"])
                for sheet in item["sheets"]
            )
        ],
    }
    report = {
        "probe": "Statbel motor vehicle fleet workbook structure and municipal geography",
        "sourcePageUrl": PAGE_URL,
        "retrievedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "summary": summary,
        "annualResults": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Probe report written to {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
