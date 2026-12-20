#!/usr/bin/env python3
"""Resolve Statbel annual VAT enterprise archives with bounded parallel requests."""
from __future__ import annotations
import concurrent.futures
import json
import urllib.request
import urllib.error
import zipfile
import io
from pathlib import Path

BASES = [
 "https://statbel.fgov.be/sites/default/files/files/opendata/btw-plichtige/rechtsvorm/",
 "https://statbel.fgov.be/sites/default/files/files/opendata/btw-plichtige/werknemersklasse/",
]
NAMES = [
 "TF_VAT_NACE_2024.zip", "TF_VAT_NACE_2025.zip",
 "TF_VAT_NACE_2025_NACEBEL2008.zip", "TF_VAT_NACE_2025_NACEBEL2025.zip",
 "TF_VAT_NACE_2025_NACE_2008.zip", "TF_VAT_NACE_2025_NACE_2025.zip",
 "TF_VAT_NACE_EMPL_2024.zip", "TF_VAT_NACE_EMPL_2025.zip",
 "TF_VAT_NACE_MDB_2025.zip",
]
URLS = [base + name for base in BASES for name in NAMES]

def probe(url):
    item={"url":url}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"BelgiumDataAtlas/1.0"},method="GET")
        with urllib.request.urlopen(req,timeout=18) as response:
            payload=response.read()
            item.update(status=response.status,bytes=len(payload),contentType=response.headers.get("Content-Type"))
        if payload[:2]==b"PK":
            with zipfile.ZipFile(io.BytesIO(payload)) as archive:
                item["files"]=[{"name":n,"bytes":archive.getinfo(n).file_size} for n in archive.namelist()]
    except urllib.error.HTTPError as error:
        item["status"]=error.code
    except Exception as error:
        item["error"]=repr(error)
    return item

with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
    results=list(pool.map(probe,URLS))
for item in results: print(json.dumps(item,ensure_ascii=False))
Path("statbel-active-vat-probe.json").write_text(json.dumps({"results":results},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
