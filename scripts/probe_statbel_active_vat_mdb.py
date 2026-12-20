#!/usr/bin/env python3
"""Inspect representative Statbel annual VAT MDB files and their municipality keys."""
from __future__ import annotations
import io, json, subprocess, tempfile, urllib.request, zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
YEARS=(2008,2016,2020,2024)
BASE="https://statbel.fgov.be/sites/default/files/files/opendata/btw-plichtige/rechtsvorm/"

def run(args, input_text=None):
    return subprocess.run(args,input=input_text,text=True,check=True,capture_output=True).stdout

report={"years":{}}
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    for year in YEARS:
        url=BASE+f"TF_VAT_NACE_MDB_{year}.zip"
        req=urllib.request.Request(url,headers={"User-Agent":"BelgiumDataAtlas/1.0"})
        with urllib.request.urlopen(req,timeout=120) as response: payload=response.read()
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            mdb_name=next(n for n in archive.namelist() if n.lower().endswith(".mdb"))
            mdb_path=tmp/mdb_name
            mdb_path.write_bytes(archive.read(mdb_name))
        tables=run(["mdb-tables","-1",str(mdb_path)]).splitlines()
        table=next((x for x in tables if x.startswith("TF_VAT_NACE_")),None)
        if not table: raise RuntimeError(f"No data table in {mdb_name}: {tables}")
        schema=run(["mdb-schema",str(mdb_path),"postgres"])
        preview=run(["mdb-export","-H","-d","|","-R","",str(mdb_path),table]).splitlines()[:4]
        report["years"][str(year)]={"url":url,"archiveBytes":len(payload),"mdb":mdb_name,"mdbBytes":mdb_path.stat().st_size,"tables":tables,"dataTable":table,"schema":schema,"preview":preview}
        print(year,table,preview[:2])
(ROOT/"statbel-active-vat-mdb-probe.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
