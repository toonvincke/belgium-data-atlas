#!/usr/bin/env python3
"""Download and normalize Statbel's 2024 municipal fiscal-income workbook.

Output is a compact, reproducible JSON file keyed by the app's 2025 NIS codes.
Raw workbooks are never committed to the repository.
"""
from __future__ import annotations

import json
import math
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
OUTPUT_PATH = ROOT / "src/data/generated/statbel-fiscal-income-2024.json"
SOURCE_PAGE = "https://statbel.fgov.be/en/themes/households/taxable-income"
SOURCE_FILE = "https://statbel.fgov.be/sites/default/files/files/documents/Huishoudens/10.9%20Fiscale%20inkomens/fisc2024_C_NL.xlsx"
ATTRIBUTION = (
    "Source: Statbel (Directorate-General Statistics - Statistics Belgium), "
    "Fiscal statistics on income, income year 2024."
)


def as_code(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, (int, float)) and float(value).is_integer():
        return str(int(value)).zfill(5)
    code = str(value).strip()
    if code.endswith(".0"):
        code = code[:-2]
    return code.zfill(5) if code.isdigit() else None


def as_number(value: Any) -> float | int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if not math.isfinite(number):
            return None
        return int(number) if number.is_integer() else round(number, 4)
    try:
        number = float(str(value).replace(",", ".").strip())
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return int(number) if number.is_integer() else round(number, 4)


def main() -> None:
    from openpyxl import load_workbook

    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_by_id = {str(m["id"]).zfill(5): m for m in municipalities}
    if len(municipality_by_id) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(municipality_by_id)}")

    request = urllib.request.Request(
        SOURCE_FILE,
        headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        if response.status != 200:
            raise SystemExit(f"Statbel download returned HTTP {response.status}")
        workbook_bytes = response.read()
    if len(workbook_bytes) < 10_000:
        raise SystemExit(f"Downloaded workbook is unexpectedly small: {len(workbook_bytes)} bytes")

    temp_path = ROOT / ".statbel-fiscal-income-2024.xlsx"
    temp_path.write_bytes(workbook_bytes)
    try:
        workbook = load_workbook(temp_path, read_only=True, data_only=True)
        if "Totaal" not in workbook.sheetnames:
            raise SystemExit(f"Expected 'Totaal' sheet; found {workbook.sheetnames}")
        sheet = workbook["Totaal"]

        header_row_index = None
        headers: list[str] = []
        for row_index, row in enumerate(sheet.iter_rows(values_only=True), start=1):
            values = [str(v).strip() if v is not None else "" for v in row]
            if "NIS code" in values and "Welvaartsindex" in values:
                header_row_index = row_index
                headers = values
                break
        if header_row_index is None:
            raise SystemExit("Could not locate the NIS code / Welvaartsindex header row")

        col = {name: headers.index(name) for name in [
            "Administratieve Eenheid",
            "NIS code",
            "Aantal aangiften met nul netto belastbaar inkomen",
            "Totaal",
            "Aantal inwoners",
            "Totaal netto belastbaar inkomen",
            "Gemiddeld inkomen per aangifte",
            "Mediaan inkomen per aangifte",
            "Gemiddeld inkomen per inwoner",
            "Welvaartsindex",
        ]}

        rows_by_code: dict[str, tuple[Any, ...]] = {}
        for row in sheet.iter_rows(min_row=header_row_index + 1, values_only=True):
            code = as_code(row[col["NIS code"]] if len(row) > col["NIS code"] else None)
            if code:
                if code in rows_by_code:
                    raise SystemExit(f"Duplicate NIS code in Statbel workbook: {code}")
                rows_by_code[code] = row

        missing = sorted(set(municipality_by_id) - set(rows_by_code))
        if missing:
            raise SystemExit(
                f"Statbel 2024 workbook does not cover {len(missing)} current municipalities: "
                + ", ".join(missing[:30])
            )

        output_rows = []
        for code, municipality in sorted(municipality_by_id.items()):
            row = rows_by_code[code]
            def number(name: str) -> float | int | None:
                return as_number(row[col[name]] if len(row) > col[name] else None)

            record = {
                "id": code,
                "name": municipality["name"],
                "sourceName": str(row[col["Administratieve Eenheid"]]).strip(),
                "zeroIncomeDeclarations": number("Aantal aangiften met nul netto belastbaar inkomen"),
                "taxDeclarations": number("Totaal"),
                "residentPopulation": number("Aantal inwoners"),
                "totalNetTaxableIncome": number("Totaal netto belastbaar inkomen"),
                "averageNetTaxableIncomePerDeclaration": number("Gemiddeld inkomen per aangifte"),
                "medianNetTaxableIncomePerDeclaration": number("Mediaan inkomen per aangifte"),
                "averageNetTaxableIncomePerResident": number("Gemiddeld inkomen per inwoner"),
                "wealthIndex": number("Welvaartsindex"),
            }
            if record["wealthIndex"] is None or record["averageNetTaxableIncomePerResident"] is None:
                raise SystemExit(f"Missing core income values for NIS {code} ({municipality['name']})")
            output_rows.append(record)

        workbook.close()
    finally:
        temp_path.unlink(missing_ok=True)

    result = {
        "metadata": {
            "datasetId": "statbel-fiscal-income-municipality-2024",
            "title": "Fiscale statistieken per gemeente — inkomstenjaar 2024",
            "publisher": "Statbel (Algemene Directie Statistiek - Statistics Belgium)",
            "sourcePage": SOURCE_PAGE,
            "sourceFile": SOURCE_FILE,
            "license": "Statbel Open Data; free of charge and without restriction for commercial and non-commercial reuse, subject to the source's terms.",
            "attribution": ATTRIBUTION,
            "referencePeriod": "Income year 2024",
            "geography": "565 Belgian municipalities, 2025 REFNIS nomenclature",
            "retrievedAt": datetime.now(timezone.utc).isoformat(),
            "recordCount": len(output_rows),
            "definitions": {
                "wealthIndex": "Average fiscal income per resident in the municipality compared with the Belgian average; Belgium = 100.",
                "averageNetTaxableIncomePerResident": "Total net taxable income divided by the resident population on 1 January of the assessment year.",
                "medianNetTaxableIncomePerDeclaration": "Median taxable income per tax declaration; it is not the median personal income per resident.",
            },
            "method": "Rows were matched to the app's official 2025 municipality list using five-character NIS codes. Aggregate regions, provinces and the German-speaking Community row were excluded. No values were estimated or interpolated.",
        },
        "municipalities": output_rows,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Downloaded {len(workbook_bytes):,} bytes from Statbel.")
    print(f"Validated and exported {len(output_rows)} of {len(municipality_by_id)} municipalities.")
    print(f"Output: {OUTPUT_PATH.relative_to(ROOT)} ({OUTPUT_PATH.stat().st_size:,} bytes)")
    print("Sample:", json.dumps(output_rows[:3], ensure_ascii=False))


if __name__ == "__main__":
    main()
