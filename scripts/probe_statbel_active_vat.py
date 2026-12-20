#!/usr/bin/env python3
"""Resolve Statbel's annual VAT-register SQLite archives and inspect their schemas."""
from __future__ import annotations
import json
import urllib.request
import urllib.error
import zipfile
import io
from pathlib import Path

BASE = "https://statbel.fgov.be/sites/default/files/files/opendata/btw-plichtige/rechtsvorm/"
CANDIDATES = [
    "TF_VAT_NACE_2008.zip",
    "TF_VAT_NACE_2010.zip",
    "TF_VAT_NACE_2016.zip",
    "TF_VAT_NACE_2020.zip",
    "TF_VAT_NACE_2024.zip",
    "TF_VAT_NACE_2025.zip",
    "TF_VAT_NACE_2025_NACEBEL2008.zip",
    "TF_VAT_NACE_2025_NACEBEL2025.zip",
    "TF_VAT_NACE_2025_NACE_2008.zip",
    "TF_VAT_NACE_2025_NACE_2025.zip",
]
ROOT = Path(__file__).resolve().parents[1]
results = []
for filename in CANDIDATES:
    url = BASE + filename
    item = {"url": url}
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = response.read()
            item.update(status=response.status, bytes=len(payload), contentType=response.headers.get("Content-Type"))
        if payload[:2] == b"PK":
            with zipfile.ZipFile(io.BytesIO(payload)) as archive:
                item["files"] = [{"name": n, "bytes": archive.getinfo(n).file_size} for n in archive.namelist()]
                for name in archive.namelist():
                    if name.lower().endswith((".sqlite", ".db")):
                        item["sqliteFile"] = name
                        item["sqliteBytes"] = archive.getinfo(name).file_size
        else:
            item["prefix"] = payload[:120].decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        item.update(status=error.code, error=str(error))
    except Exception as error:
        item.update(error=repr(error))
    results.append(item)
    print(item)
report = {"candidates": results}
(ROOT / "statbel-active-vat-probe.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
