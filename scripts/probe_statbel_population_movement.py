#!/usr/bin/env python3
"""Discover and inspect Statbel's official Pop_move_92-26 EN attachment."""
from __future__ import annotations

import json
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

OUT = Path("artifacts/statbel-population-movement")
PAGE_URL = "https://statbel.fgov.be/en/themes/population/population-movement"
TARGET = "population movement per municipality since 1992"
FALLBACK_URLS = [
    "https://statbel.fgov.be/sites/default/files/files/documents/bevolking/5.2%20Loop%20van%20de%20bevolking/pop1992-mov_nl.xlsx",
    "https://statbel.fgov.be/sites/default/files/documents/bevolking/5.2%20Loop%20van%20de%20bevolking/pop1992-mov_nl.xlsx",
]


class Parser(HTMLParser):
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
        if self.href is not None:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self.href is not None:
            self.links.append({"href": self.href, "text": " ".join(" ".join(self.text).split())})
            self.href = None
            self.text = []


def fetch(url):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Belgium-Data-Atlas-Source-Audit/1.0",
            "Accept": "text/html,application/xhtml+xml,application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        return response.status, response.headers.get("Content-Type"), response.read()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    status, content_type, page = fetch(PAGE_URL)
    html = page.decode("utf-8", errors="replace")
    if "support ID" in html or "enable JavaScript" in html:
        raise RuntimeError("Statbel returned an anti-bot challenge.")
    parser = Parser()
    parser.feed(html)
    candidates = [link for link in parser.links if link["text"].strip().lower() == TARGET]
    if len(candidates) != 1:
        relevant = [link for link in parser.links if "pop_move" in link["text"].lower() or "population movement" in link["text"].lower()]
        raise RuntimeError(f"Expected one '{TARGET}' link, found {len(candidates)}; relevant={relevant[:20]}")
    url = candidates[0]["href"]
    if url.startswith("/"):
        url = "https://statbel.fgov.be" + url
    elif url.startswith("//"):
        url = "https:" + url
    if not url.startswith("https://statbel.fgov.be/"):
        raise RuntimeError(f"Unexpected download host: {url}")

    download_errors = []
    downloaded_url = url
    try:
        status, file_type, payload = fetch(downloaded_url)
    except Exception as error:
        download_errors.append(f"{downloaded_url}: {error}")
        payload = b""
        status = 0
        file_type = None
    if not payload:
        for fallback in FALLBACK_URLS:
            try:
                downloaded_url = fallback
                status, file_type, payload = fetch(downloaded_url)
                if payload:
                    break
            except Exception as error:
                download_errors.append(f"{fallback}: {error}")
    if status != 200 or len(payload) < 1000:
        raise RuntimeError(f"All official Statbel download URLs failed: {download_errors}")
    suffix = ".pdf" if payload.startswith(b"%PDF") else ".xlsx" if payload.startswith(b"PK") else ".bin"
    downloaded = OUT / f"population-movement-92-26{suffix}"
    downloaded.write_bytes(payload)

    report = {
        "sourcePage": PAGE_URL,
        "downloadUrl": downloaded_url,
        "httpStatus": status,
        "contentType": file_type,
        "downloadBytes": len(payload),
        "fileType": suffix,
    }
    if suffix == ".xlsx":
        from openpyxl import load_workbook
        workbook = load_workbook(downloaded, read_only=True, data_only=True)
        report["sheets"] = []
        for sheet in workbook.worksheets:
            preview = []
            for row in sheet.iter_rows(min_row=1, max_row=min(sheet.max_row or 20, 35), max_col=min(sheet.max_column or 20, 20), values_only=True):
                preview.append([value.isoformat() if hasattr(value, "isoformat") else value for value in row])
            report["sheets"].append({"name": sheet.title, "rows": sheet.max_row, "columns": sheet.max_column, "preview": preview})
        workbook.close()
    elif suffix == ".pdf":
        from pypdf import PdfReader
        pdf = PdfReader(str(downloaded))
        report["pageCount"] = len(pdf.pages)
        report["pages"] = [
            {"page": index + 1, "text": (pdf.pages[index].extract_text() or "")[:12000]}
            for index in range(min(len(pdf.pages), 12))
        ]
    else:
        report["firstBytes"] = payload[:2000].decode("utf-8", errors="replace")

    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key not in ("pages", "sheets")}, ensure_ascii=False, indent=2))
    if "sheets" in report:
        print(json.dumps(report["sheets"], ensure_ascii=False, indent=2)[:12000])
    if "pages" in report:
        print(json.dumps(report["pages"], ensure_ascii=False, indent=2)[:12000])


if __name__ == "__main__":
    main()
