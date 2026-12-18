#!/usr/bin/env python3
"""Inspect Statbel's official municipal population-density download and workbook layout."""
from __future__ import annotations

import io
import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

from openpyxl import load_workbook

PAGE = "https://statbel.fgov.be/nl/themas/bevolking/bevolkingsdichtheid"
OUT = Path("statbel-density-source")
OUT.mkdir(exist_ok=True)


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self.href: str | None = None
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            self.links.append((" ".join(" ".join(self.text).split()), self.href))
            self.href = None
            self.text = []


request = urllib.request.Request(
    PAGE,
    headers={"User-Agent": "Mozilla/5.0 (compatible; BelgiumDataAtlas/1.0; +https://github.com/toonvincke/belgium-data-atlas)"},
)
with urllib.request.urlopen(request, timeout=60) as response:
    html = response.read().decode("utf-8", errors="replace")
print(f"Statbel page downloaded: {len(html):,} bytes")
parser = LinkParser()
parser.feed(html)
matches = [
    (label, href) for label, href in parser.links
    if "dicht" in label.lower() and ("1992" in label or "2026" in label or "gemeente" in label.lower())
]
if not matches:
    matches = [
        (label, href) for label, href in parser.links
        if "dicht" in href.lower() or ("density" in href.lower() and href.lower().endswith((".xlsx", ".xls", ".zip")))
    ]
for label, href in matches:
    print(f"Candidate link: {label!r} -> {href}")
if not matches:
    raise SystemExit("No municipal density download link found in the Statbel page HTML.")

label, href = matches[0]
url = urllib.parse.urljoin(PAGE, href)
print(f"Downloading: {url}")
request = urllib.request.Request(url, headers={"User-Agent": "BelgiumDataAtlas-data-ingestion/1.0"})
with urllib.request.urlopen(request, timeout=90) as response:
    payload = response.read()
    final_url = response.geturl()
    content_type = response.headers.get("Content-Type", "")
print(f"Downloaded {len(payload):,} bytes; final URL: {final_url}; content type: {content_type}")
if len(payload) < 10_000:
    raise SystemExit("Downloaded file is unexpectedly small.")
file_path = OUT / "statbel-population-density-source.xlsx"
file_path.write_bytes(payload)
workbook = load_workbook(io.BytesIO(payload), read_only=True, data_only=True)
print("Worksheets:", workbook.sheetnames)
for sheet_name in workbook.sheetnames[:8]:
    sheet = workbook[sheet_name]
    print(f"--- {sheet_name} ---")
    for row in sheet.iter_rows(min_row=1, max_row=12, values_only=True):
        print(repr(row[:12]))
workbook.close()
