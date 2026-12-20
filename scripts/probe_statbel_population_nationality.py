#!/usr/bin/env python3
"""Resolve and inspect Statbel's municipal nationality-stock and country-of-birth files."""
from __future__ import annotations

import json
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urljoin, urlparse

from openpyxl import load_workbook

PAGE_URL = "https://statbel.fgov.be/en/themes/population/structure-population"
OUTPUT = Path("artifacts/statbel-population-nationality-probe.json")
USER_AGENT = "Mozilla/5.0 (compatible; BelgiumInsightDataAudit/1.0)"
TARGETS = {
    "nationality_stock": "population per nationality and gender, per municipality since 1992",
    "country_of_birth": "population per country of birth",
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


def request_bytes(url: str, timeout: int = 150) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def inspect_xlsx(path: Path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheets = []
    for worksheet in workbook.worksheets:
        preview = [
            [value if isinstance(value, (str, int, float, bool)) or value is None else str(value)
             for value in row]
            for row in worksheet.iter_rows(min_row=1, max_row=min(20, worksheet.max_row or 20), values_only=True)
        ]
        sheets.append({
            "name": worksheet.title,
            "max_row": worksheet.max_row,
            "max_column": worksheet.max_column,
            "first_rows": preview,
        })
    workbook.close()
    return sheets


def main() -> None:
    page = request_bytes(PAGE_URL, timeout=60)
    parser = AnchorParser()
    parser.feed(page.decode("utf-8", errors="replace"))
    result = {"page_url": PAGE_URL, "page_bytes": len(page), "sources": {}, "spreadsheet_links": []}
    for key, phrase in TARGETS.items():
        matches = [item for item in parser.links if phrase in item["text"].lower()]
        result["sources"][key] = {"matches": matches}
        if not matches:
            continue
        file_url = urljoin(PAGE_URL, matches[0]["href"])
        result["sources"][key]["url"] = file_url
        try:
            payload = request_bytes(file_url)
            filename = Path(urlparse(file_url).path).name or f"{key}.xlsx"
            output = Path("artifacts") / filename
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(payload)
            result["sources"][key]["download_bytes"] = len(payload)
            result["sources"][key]["artifact_path"] = str(output)
            if filename.lower().endswith((".xlsx", ".xlsm")):
                result["sources"][key]["sheets"] = inspect_xlsx(output)
            else:
                result["sources"][key]["preview"] = payload[:2000].decode("utf-8", errors="replace")
        except Exception as error:
            result["sources"][key]["download_error"] = f"{type(error).__name__}: {error}"

    result["spreadsheet_links"] = [
        item for item in parser.links
        if any(ext in item["href"].lower() for ext in (".xlsx", ".xls", ".csv"))
    ]
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Fetched Statbel structure page: {len(page):,} bytes")
    for key, source in result["sources"].items():
        print(f"{key}: {source.get('url', 'link not found')} — {source.get('download_bytes', 'not downloaded')} bytes")
        if "download_error" in source:
            print(f"  download error: {source['download_error']}")
        for sheet in source.get("sheets", []):
            print(f"  - {sheet['name']}: {sheet['max_row']} rows × {sheet['max_column']} columns")
            for row in sheet["first_rows"][:8]:
                print("    ", row)


if __name__ == "__main__":
    main()
