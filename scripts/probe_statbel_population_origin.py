#!/usr/bin/env python3
"""Read-only inspection of Statbel's official population-by-origin downloads."""
from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from openpyxl import load_workbook

PAGE_URL = "https://statbel.fgov.be/nl/themas/bevolking/structuur-van-de-bevolking/herkomst"
OUT = Path("statbel-population-origin-probe")
OUT.mkdir(exist_ok=True)
KEYWORDS = (
    "herkomst", "origin", "geboorteland", "country of birth",
    "gemeente", "municipality", "nationaliteit", "nationality",
)


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.href = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data):
        if self.href is not None:
            self.text.append(data.strip())

    def handle_endtag(self, tag):
        if tag == "a" and self.href is not None:
            self.links.append({"href": self.href, "text": " ".join(x for x in self.text if x)})
            self.href = None
            self.text = []


def inspect_workbook(path: Path) -> dict:
    book = load_workbook(path, read_only=True, data_only=True)
    result = {"sheet_count": len(book.sheetnames), "sheets": []}
    for sheet_name in book.sheetnames:
        sheet = book[sheet_name]
        preview = []
        for row in sheet.iter_rows(min_row=1, max_row=min(sheet.max_row or 1, 15),
                                   min_col=1, max_col=min(sheet.max_column or 1, 18),
                                   values_only=True):
            preview.append([None if value is None else str(value)[:160] for value in row])
        result["sheets"].append({
            "name": sheet_name,
            "max_row": sheet.max_row,
            "max_column": sheet.max_column,
            "preview": preview,
        })
    book.close()
    return result


def main():
    session = requests.Session()
    session.headers.update({
        "User-Agent": "BelgiumInsight-Statbel-Origin-Probe/1.0",
        "Accept": "text/html,application/xhtml+xml,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
    })
    report = {"page_url": PAGE_URL, "links": [], "downloads": []}
    page = session.get(PAGE_URL, timeout=60)
    page.raise_for_status()
    (OUT / "official-page.html").write_text(page.text, encoding="utf-8")
    parser = LinkParser()
    parser.feed(page.text)

    candidates = []
    for link in parser.links:
        href = urljoin(page.url, link["href"])
        path = urlparse(href).path.casefold()
        text = f"{link['text']} {href}".casefold()
        is_download = bool(re.search(r"\.(xlsx?|csv|zip|txt)(?:$|[?#])", path))
        if is_download and any(keyword in text for keyword in KEYWORDS):
            candidates.append({**link, "url": href})
    # Keep all spreadsheet downloads as a fallback if the page's labels are generic.
    if not candidates:
        for link in parser.links:
            href = urljoin(page.url, link["href"])
            path = urlparse(href).path.casefold()
            if re.search(r"\.(xlsx?|csv|zip|txt)(?:$|[?#])", path):
                candidates.append({**link, "url": href})

    unique = {item["url"]: item for item in candidates}
    candidates = list(unique.values())
    report["links"] = candidates

    for index, item in enumerate(candidates, start=1):
        url = item["url"]
        record = {"label": item["text"], "url": url}
        try:
            response = session.get(url, timeout=180, stream=True)
            response.raise_for_status()
            filename = Path(urlparse(response.url).path).name or f"download-{index}.bin"
            target = OUT / f"{index:02d}-{filename}"
            total = 0
            with target.open("wb") as handle:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        total += len(chunk)
                        if total > 100 * 1024 * 1024:
                            raise ValueError("Download exceeded 100 MB inspection limit")
                        handle.write(chunk)
            record.update({
                "status": response.status_code,
                "content_type": response.headers.get("content-type"),
                "bytes": total,
                "filename": target.name,
            })
            if target.suffix.casefold() in {".xlsx", ".xlsm"}:
                record["workbook"] = inspect_workbook(target)
            else:
                record["preview"] = target.read_bytes()[:2000].decode("utf-8", errors="replace")
        except Exception as exc:
            record["error"] = repr(exc)
        report["downloads"].append(record)

    (OUT / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "page_status": page.status_code,
        "candidate_count": len(candidates),
        "downloads": [
            {
                "url": item["url"],
                "bytes": item.get("bytes"),
                "error": item.get("error"),
                "sheets": [
                    {"name": sheet["name"], "rows": sheet["max_row"], "columns": sheet["max_column"]}
                    for sheet in item.get("workbook", {}).get("sheets", [])
                ],
            }
            for item in report["downloads"]
        ],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
