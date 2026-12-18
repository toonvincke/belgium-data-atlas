#!/usr/bin/env python3
"""Download and inspect Statbel's 2026 municipal population age-structure archive.

This is a source-schema probe only. It deliberately does not publish processed
statistics: the exact columns, geographic coverage and age categories must be
validated before the median-age indicator can be switched from demo to real.
"""
from __future__ import annotations

import csv
import json
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "age-structure-probe"
SOURCE_PAGE = "https://statbel.fgov.be/en/open-data?category=89"
SOURCE_FILE = (
    "https://statbel.fgov.be/sites/default/files/files/opendata/"
    "bevolking%20naar%20woonplaats%2C%20nationaliteit%20burgelijke%20staat%20"
    "%2C%20leeftijd%20en%20geslacht/TF_SOC_POP_STRUCT_2026.zip"
)


def decode_table(payload: bytes) -> tuple[str, str, list[list[str]]]:
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            decoded = payload.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise SystemExit("Could not decode the archive's text table.")

    sample = decoded[:8192]
    candidates = (";", "\t", ",", "|")
    delimiter = max(candidates, key=sample.count)
    rows = list(csv.reader(decoded.splitlines(), delimiter=delimiter))
    return encoding, delimiter, rows


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        SOURCE_FILE,
        headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = response.read()
        print(f"Statbel download: HTTP {response.status}; {len(payload):,} bytes")
        final_url = response.geturl()

    if len(payload) < 10_000:
        raise SystemExit(f"Downloaded archive is unexpectedly small: {len(payload)} bytes")

    archive_path = OUT_DIR / "TF_SOC_POP_STRUCT_2026.zip"
    archive_path.write_bytes(payload)
    if not zipfile.is_zipfile(archive_path):
        raise SystemExit("Statbel response is not a ZIP archive.")

    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        tabular = [
            name for name in names
            if name.lower().endswith((".txt", ".csv", ".tsv"))
            and not name.endswith("/")
        ]
        if not tabular:
            raise SystemExit(f"No TXT/CSV table found in archive: {names}")
        selected = next(
            (name for name in tabular if "2026" in name.lower()),
            tabular[0],
        )
        encoding, delimiter, rows = decode_table(archive.read(selected))

    if not rows:
        raise SystemExit("The selected table is empty.")
    preview = {
        "sourcePage": SOURCE_PAGE,
        "sourceFile": SOURCE_FILE,
        "finalUrl": final_url,
        "retrievedAt": datetime.now(timezone.utc).isoformat(),
        "archiveBytes": len(payload),
        "archiveFiles": names,
        "selectedTable": selected,
        "encoding": encoding,
        "delimiter": "\\t" if delimiter == "\t" else delimiter,
        "rowCountIncludingHeader": len(rows),
        "columnCount": len(rows[0]),
        "header": rows[0],
        "previewRows": rows[1:13],
    }
    preview_path = OUT_DIR / "preview.json"
    preview_path.write_text(
        json.dumps(preview, ensure_ascii=False, indent=2) + "\\n",
        encoding="utf-8",
    )
    print(f"Archive files: {names}")
    print(f"Selected table: {selected}")
    print(f"Encoding: {encoding}; delimiter: {preview['delimiter']}")
    print(f"Columns ({len(rows[0])}): {rows[0]}")
    for row in rows[1:6]:
        print(row)
    print(f"Preview written to {preview_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
