#!/usr/bin/env python3
"""Resolve, download and validate Statbel's municipal nationality-change workbook."""
from __future__ import annotations

import json
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from tempfile import NamedTemporaryFile

from openpyxl import load_workbook

PAGE_URL = "https://statbel.fgov.be/en/themes/population/population-movement/changes-nationality"
TARGET_TEXT = "non-belgians who became belgian 1992-2025 per municipality"
MUNICIPALITIES_URL = (
    "https://raw.githubusercontent.com/toonvincke/belgium-data-atlas/main/"
    "src/data/generated/municipalities.json"
)
OUTPUT = Path("artifacts/statbel-nationality-change-probe.json")
RAW_OUTPUT = Path("artifacts/pop-naturalisation_NL.xlsx")
USER_AGENT = "Mozilla/5.0 (compatible; BelgiumInsightDataAudit/1.0)"

PROVINCE_CODES = {
    "Antwerpen": "10000",
    "Vlaams-Brabant": "20001",
    "Waals-Brabant": "20002",
    "West-Vlaanderen": "30000",
    "Oost-Vlaanderen": "40000",
    "Henegouwen": "50000",
    "Luik": "60000",
    "Limburg": "70000",
    "Luxemburg": "80000",
    "Namen": "90000",
}
REGION_CODES = {
    "Vlaanderen": "02000",
    "Wallonië": "03000",
    "Brussel": "04000",
}


class AnchorParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.href = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data):
        if self.href:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self.href:
            self.links.append({"href": self.href, "text": " ".join(" ".join(self.text).split())})
            self.href = None
            self.text = []


def request_bytes(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=45) as response:
        return response.read()


def main() -> None:
    page_bytes = request_bytes(PAGE_URL)
    parser = AnchorParser()
    parser.feed(page_bytes.decode("utf-8", errors="replace"))
    matches = [item for item in parser.links if TARGET_TEXT in item["text"].lower()]
    if not matches:
        raise RuntimeError("Could not resolve the official municipal nationality-change workbook link.")
    file_url = matches[0]["href"]

    payload = request_bytes(file_url)
    RAW_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    RAW_OUTPUT.write_bytes(payload)

    with NamedTemporaryFile(suffix=".xlsx") as source_file:
        source_file.write(payload)
        source_file.flush()
        workbook = load_workbook(source_file.name, read_only=True, data_only=True)
        worksheet = workbook.active
        rows = list(worksheet.iter_rows(values_only=True))
        workbook.close()

    header = rows[1]
    years = [int(value) for value in header[2:]]
    workbook_rows = {}
    for row in rows[2:]:
        if row[0] is None:
            continue
        code = str(row[0]).zfill(5)
        workbook_rows[code] = {
            "name": row[1],
            "values": [int(value) if value is not None else None for value in row[2:]],
        }

    municipality_payload = json.loads(request_bytes(MUNICIPALITIES_URL).decode("utf-8"))
    current_municipalities = {
        str(item["id"]).zfill(5): item for item in municipality_payload
    }
    current_codes = set(current_municipalities)
    workbook_codes = set(workbook_rows)
    aggregate_codes = {
        code for code in workbook_codes
        if code.endswith("000") or code in {"20001", "20002"}
    }
    workbook_municipality_codes = workbook_codes - aggregate_codes
    missing_codes = sorted(current_codes - workbook_municipality_codes)
    extra_codes = sorted(workbook_municipality_codes - current_codes)

    country = workbook_rows["01000"]["values"]
    region_rows = {code: workbook_rows[code]["values"] for code in REGION_CODES.values()}
    province_rows = {code: workbook_rows[code]["values"] for code in PROVINCE_CODES.values()}

    blank_values = sum(
        value is None
        for code in workbook_municipality_codes
        for value in workbook_rows[code]["values"]
    )
    negative_values = sum(
        value < 0
        for code in workbook_municipality_codes
        for value in workbook_rows[code]["values"]
        if value is not None
    )

    municipality_total_mismatches = []
    region_total_mismatches = []
    province_total_mismatches = []
    province_counts = {}
    region_counts = {}
    for municipality in current_municipalities.values():
        province_counts[municipality["province"]] = province_counts.get(municipality["province"], 0) + 1
        region_counts[municipality["region"]] = region_counts.get(municipality["region"], 0) + 1

    for index, year in enumerate(years):
        municipal_total = sum(workbook_rows[code]["values"][index] or 0 for code in current_codes if code in workbook_rows)
        regional_total = sum(region_rows[code][index] or 0 for code in REGION_CODES.values())
        if municipal_total != country[index]:
            municipality_total_mismatches.append({"year": year, "municipal": municipal_total, "belgium": country[index]})
        if regional_total != country[index]:
            region_total_mismatches.append({"year": year, "regions": regional_total, "belgium": country[index]})

        for province_name, province_code in PROVINCE_CODES.items():
            member_codes = [
                code for code, municipality in current_municipalities.items()
                if municipality["province"] == province_name
            ]
            member_total = sum(workbook_rows[code]["values"][index] or 0 for code in member_codes if code in workbook_rows)
            if member_total != province_rows[province_code][index]:
                province_total_mismatches.append({
                    "year": year, "province": province_name,
                    "municipal": member_total, "published": province_rows[province_code][index],
                })

    result = {
        "page_url": PAGE_URL,
        "page_bytes": len(page_bytes),
        "matching_links": matches,
        "candidate_file_url": file_url,
        "download_bytes": len(payload),
        "sheet_name": worksheet.title,
        "worksheet_rows_including_headers": len(rows),
        "worksheet_columns": len(header),
        "years": years,
        "workbook_data_rows": len(workbook_rows),
        "current_municipality_count": len(current_codes),
        "workbook_municipality_count": len(workbook_municipality_codes),
        "missing_current_municipality_codes": missing_codes,
        "extra_non_municipality_codes": extra_codes,
        "municipalities_by_province": province_counts,
        "municipalities_by_region": region_counts,
        "blank_municipal_values": blank_values,
        "negative_municipal_values": negative_values,
        "municipality_total_mismatches": municipality_total_mismatches,
        "region_total_mismatches": region_total_mismatches,
        "province_total_mismatches": province_total_mismatches,
        "belgium_2025_acquisitions": country[years.index(2025)],
        "belgium_1992_acquisitions": country[years.index(1992)],
        "first_rows": [
            [value if isinstance(value, (str, int, float, bool)) or value is None else str(value) for value in row]
            for row in rows[:12]
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Official file: {file_url}")
    print(f"Downloaded {len(payload):,} bytes; {len(workbook_rows)} data rows; years {years[0]}–{years[-1]}")
    print(f"Municipality coverage: {len(workbook_municipality_codes)}/{len(current_codes)} current codes")
    print(f"Missing codes: {len(missing_codes)}; extra non-municipality codes: {len(extra_codes)}")
    print(f"Blank values: {blank_values}; negative values: {negative_values}")
    print(f"Aggregate mismatches: municipalities={len(municipality_total_mismatches)}, regions={len(region_total_mismatches)}, provinces={len(province_total_mismatches)}")
    print(f"Belgium 2025 acquisitions: {country[years.index(2025)]:,}")


if __name__ == "__main__":
    main()
