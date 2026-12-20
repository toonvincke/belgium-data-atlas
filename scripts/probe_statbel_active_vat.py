#!/usr/bin/env python3
"""Resolve Statbel annual VAT enterprise archive naming conventions."""
from __future__ import annotations
import concurrent.futures, json, urllib.request, urllib.error, zipfile, io
from pathlib import Path

BASES=[
 "https://statbel.fgov.be/sites/default/files/files/opendata/btw-plichtige/rechtsvorm/",
 "https://statbel.fgov.be/sites/default/files/files/opendata/btw-plichtige/werknemersklasse/",
]
NAMES=[]
for year in (2008,2016,2020,2023,2024,2025):
    NAMES.extend([
      f"TF_VAT_NACE_{year}.zip",
      f"TF_VAT_NACE_{year}.sqlite.zip",
      f"TF_VAT_NACE_{year}_sqlite.zip",
      f"TF_VAT_NACE_{year}_MDB.zip",
      f"TF_VAT_NACE_MDB_{year}.zip",
      f"TF_VAT_NACE_{year}.MDB.zip",
      f"TF_VAT_NACE_{year}_NACE2008.zip",
      f"TF_VAT_NACE_{year}_NACEBEL2008.zip",
      f"TF_VAT_NACE_{year}_NACEBEL_2008.zip",
      f"TF_VAT_NACE_{year}_NACE2025.zip",
      f"TF_VAT_NACE_{year}_NACEBEL2025.zip",
    ])
URLS=[base+name for base in BASES for name in NAMES]

def probe(url):
    item={"url":url}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"BelgiumDataAtlas/1.0"},method="GET")
        with urllib.request.urlopen(req,timeout=12) as response:
            payload=response.read()
            item.update(status=response.status,bytes=len(payload),contentType=response.headers.get("Content-Type"))
        if payload[:2]==b"PK":
            with zipfile.ZipFile(io.BytesIO(payload)) as z:
                item["files"]=[{"name":n,"bytes":z.getinfo(n).file_size} for n in z.namelist()]
    except urllib.error.HTTPError as error: item["status"]=error.code
    except Exception as error: item["error"]=repr(error)
    return item

with concurrent.futures.ThreadPoolExecutor(max_workers=32) as pool:
    results=list(pool.map(probe,URLS))
for x in results:
    if x.get("status")==200 or x.get("error"): print(json.dumps(x,ensure_ascii=False))
Path("statbel-active-vat-probe.json").write_text(json.dumps({"results":results},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
