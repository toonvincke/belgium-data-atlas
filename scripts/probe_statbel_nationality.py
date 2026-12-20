#!/usr/bin/env python3
"""Resolve and inspect Statbel's small municipality-level nationality-change file."""
from __future__ import annotations

import json
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urljoin

from openpyxl import load_workbook

PAGE_URL = "https://statbel.fgov.be/en/themes/population/population-movement/changes-nationality"
TARGET_TEXT = "non-belgians who became belgian 1992-2025 per municipality"
OUTPUT = Path("artifacts/statbel-nationality-change-probe.json")
USER_AGENT = "Mozilla/5.0 (compatible; BelgiumInsightDataAudit/1.0)"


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
    matches = [
        item for item in parser.links
        if TARGET_TEXT in item["text"].lower()
    ]
    file_url = urljoin(PAGE_URL, matches[0]["href"]) if matches else None
    result = {
        "page_url": PAGE_URL,
        "page_bytes": len(page_bytes),
        "matching_links": matches,
        "candidate_file_url": file_url,
        "all_spreadsheet_links": [
            item for item in parser.links
            if any(ext in item["href"].lower() for ext in (".xlsx", ".xls", ".csv"))
        ],
    }

    if file_url:
        payload = request_bytes(file_url)
        raw_workbook = Path("artifacts/pop-naturalisation_NL.xlsx")
        raw_workbook.parent.mkdir(parents=True, exist_ok=True)
        raw_workbook.write_bytes(payload)
        with NamedTemporaryFile(suffix=".xlsx") as source_file:
            source_file.write(payload)
            source_file.flush()
            workbook = load_workbook(source_file.name, read_only=True, data_only=True)
            sheets = []
            for worksheet in workbook.worksheets:
                rows = [
                    [value if isinstance(value, (str, int, float, bool)) or value is None else str(value)
                     for value in row]
                    for row in worksheet.iter_rows(min_row=1, max_row=min(25, worksheet.max_row or 25), values_only=True)
                ]
                sheets.append({
                    "name": worksheet.title,
                    "max_row": worksheet.max_row,
                    "max_column": worksheet.max_column,
                    "first_rows": rows,
                })
            workbook.close()
        result["download_bytes"] = len(payload)
        result["sheet_count"] = len(sheets)
        result["sheets"] = sheets

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Fetched Statbel page: {len(page_bytes):,} bytes")
    print(f"Matching municipal dataset links: {len(matches)}")
    if file_url:
        print(f"Candidate file URL: {file_url}")
        print(f"Downloaded workbook: {result['download_bytes']:,} bytes")
        for sheet in result["sheets"]:
            print(f"- {sheet['name']}: {sheet['max_row']} rows × {sheet['max_column']} columns")
            for row in sheet["first_rows"][:10]:
                print("  ", row)
    else:
        print("No matching workbook link found. Spreadsheet links:")
        for item in result["all_spreadsheet_links"]:
            print(f"- {item['text']}: {item['href']}")


if __name__ == "__main__":
    main()
