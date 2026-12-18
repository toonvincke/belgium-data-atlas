#!/usr/bin/env python3
"""Find and inspect Statbel's official municipal population time-series download."""
from __future__ import annotations

import json
import re
import urllib.request
import zipfile
from html.parser import HTMLParser
from pathlib import Path

PAGE = "https://statbel.fgov.be/en/themes/population/structure-population"
OUT = Path("statbel-population-source")


class AnchorParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.current = {"href": dict(attrs).get("href", ""), "text": ""}

    def handle_data(self, data):
        if self.current is not None:
            self.current["text"] += data

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self.current is not None:
            self.links.append(self.current)
            self.current = None


def main():
    request = urllib.request.Request(PAGE, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        html = response.read().decode("utf-8", errors="replace")
        print(f"Statbel page: HTTP {response.status}; {len(html):,} bytes")

    parser = AnchorParser()
    parser.feed(html)
    matches = [
        link for link in parser.links
        if "population per municipality on 1 january" in re.sub(r"\s+", " ", link["text"].lower())
        and "1992-2026" in re.sub(r"\s+", " ", link["text"].lower())
    ]
    if not matches:
        raise SystemExit("Could not find the official 'Population per municipality on 1 January (1992-2026)' download link.")

    link = matches[0]
    url = link["href"]
    if url.startswith("/"):
        url = "https://statbel.fgov.be" + url
    elif url.startswith("//"):
        url = "https:" + url
    print(f"Matched link text: {re.sub(r'\s+', ' ', link['text']).strip()}")
    print(f"Download URL: {url}")

    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = response.read()
        content_type = response.headers.get("Content-Type", "")
        final_url = response.geturl()
        print(f"Download: HTTP {response.status}; {len(payload):,} bytes; {content_type}; final URL {final_url}")

    OUT.mkdir(exist_ok=True)
    suffix = ".xlsx" if payload[:2] == b"PK" and b"xl/" in payload[:5000] else ".zip" if payload[:2] == b"PK" else ".csv"
    raw_path = OUT / ("population-1992-2026" + suffix)
    raw_path.write_bytes(payload)
    preview = {"page": PAGE, "downloadUrl": url, "finalUrl": final_url, "contentType": content_type, "bytes": len(payload), "file": str(raw_path)}

    if suffix == ".xlsx":
        from openpyxl import load_workbook
        workbook = load_workbook(raw_path, read_only=True, data_only=True)
        preview["sheets"] = []
        for sheet in workbook.worksheets:
            rows = []
            for row in sheet.iter_rows(min_row=1, max_row=min(sheet.max_row or 1, 16), values_only=True):
                rows.append([str(v) if v is not None else None for v in row[:18]])
            preview["sheets"].append({"name": sheet.title, "rows": sheet.max_row, "columns": sheet.max_column, "preview": rows})
            print(f"SHEET {sheet.title}: {sheet.max_row} rows x {sheet.max_column} columns")
            for row in rows[:10]:
                print(row)
        workbook.close()
    elif suffix == ".zip":
        with zipfile.ZipFile(raw_path) as archive:
            preview["archiveFiles"] = archive.namelist()
            print("ZIP contents:", archive.namelist())
            for name in archive.namelist():
                if name.lower().endswith((".csv", ".txt")):
                    content = archive.read(name).decode("utf-8-sig", errors="replace")
                    print(f"CSV PREVIEW {name}:")
                    print("\n".join(content.splitlines()[:12]))
                    preview["csvPreview"] = {"name": name, "lines": content.splitlines()[:12]}
                    break
    else:
        text = payload.decode("utf-8-sig", errors="replace")
        print("\n".join(text.splitlines()[:12]))
        preview["csvPreview"] = text.splitlines()[:12]

    (OUT / "preview.json").write_text(json.dumps(preview, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Inspection complete.")


if __name__ == "__main__":
    main()
