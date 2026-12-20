#!/usr/bin/env python3
"""One-off source audit for Statbel's municipal population-by-origin workbook.

This script discovers the official download link from Statbel's public page,
downloads the workbook and emits a structural report. It deliberately does not
interpret or publish any values until the schema and geography are reviewed.
"""
from __future__ import annotations

import json
import re
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

PAGE_URL = "https://statbel.fgov.be/en/themes/population/structure-population/origin"
TARGET_LABEL = "origin per municipality"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts"
WORKBOOK_PATH = OUT / "statbel-origin-per-municipality.xlsx"
REPORT_PATH = OUT / "statbel-origin-workbook-report.json"


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[dict[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href is not None:
            self.links.append({"href": self._href, "text": " ".join(" ".join(self._text).split())})
            self._href = None
            self._text = []


def fetch(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Belgium-Data-Atlas-Source-Audit/1.0 (research; contact: data-maintenance)",
            "Accept": "text/html,application/xhtml+xml,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} for {url}")
        return response.read()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    page_bytes = fetch(PAGE_URL)
    html = page_bytes.decode("utf-8", errors="replace")
    if "support ID" in html or "enable JavaScript" in html:
        raise RuntimeError("Statbel returned an anti-bot challenge instead of the source page.")

    parser = LinkParser()
    parser.feed(html)
    candidates = [
        item for item in parser.links
        if item["text"].strip().lower() == TARGET_LABEL
    ]
    if len(candidates) != 1:
        relevant = [
            item for item in parser.links
            if "origin" in item["text"].lower() or "herkomst" in item["text"].lower()
        ]
        raise RuntimeError(
            "Expected exactly one official 'Origin per municipality' link; "
            f"found {len(candidates)}. Relevant links: {json.dumps(relevant[:30], ensure_ascii=False)}"
        )

    download_url = candidates[0]["href"]
    if download_url.startswith("/"):
        download_url = "https://statbel.fgov.be" + download_url
    elif download_url.startswith("//"):
        download_url = "https:" + download_url
    if not download_url.startswith("https://statbel.fgov.be/"):
        raise RuntimeError(f"Unexpected non-Statbel download host: {download_url}")

    workbook_bytes = fetch(download_url)
    if len(workbook_bytes) < 100_000:
        raise RuntimeError(f"Downloaded workbook unexpectedly small: {len(workbook_bytes)} bytes")
    WORKBOOK_PATH.write_bytes(workbook_bytes)

    workbook = load_workbook(WORKBOOK_PATH, read_only=True, data_only=True)
    sheets: list[dict[str, Any]] = []
    for sheet in workbook.worksheets:
        preview = []
        for row in sheet.iter_rows(min_row=1, max_row=min(sheet.max_row or 20, 25), max_col=min(sheet.max_column or 20, 20), values_only=True):
            preview.append([value.isoformat() if hasattr(value, "isoformat") else value for value in row])
        sheets.append({
            "name": sheet.title,
            "max_row": sheet.max_row,
            "max_column": sheet.max_column,
            "preview": preview,
        })
    workbook.close()

    report = {
        "source_page": PAGE_URL,
        "download_url": download_url,
        "download_bytes": len(workbook_bytes),
        "sheet_names": [sheet["name"] for sheet in sheets],
        "sheets": sheets,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(json.dumps({
        "download_url": download_url,
        "download_bytes": len(workbook_bytes),
        "sheet_names": report["sheet_names"],
        "sheet_dimensions": [
            {"name": sheet["name"], "rows": sheet["max_row"], "columns": sheet["max_column"]}
            for sheet in sheets
        ],
        "report": str(REPORT_PATH.relative_to(ROOT)),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
