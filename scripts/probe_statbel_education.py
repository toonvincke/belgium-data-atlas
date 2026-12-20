#!/usr/bin/env python3
"""Inspect Statbel Census 2021 municipal educational-attainment sources."""
from __future__ import annotations
import csv, io, json, urllib.request, zipfile
from pathlib import Path
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 "municipality_25_64_xlsx":"https://statbel.fgov.be/sites/default/files/files/documents/Census2021/T01_EDU4_BE_2564_NL.XLSX",
 "statistical_sector_txt_zip":"https://statbel.fgov.be/sites/default/files/files/opendata/TF_CENSUS_2021/TF_CENSUS_2021_S11.zip",
}
report={"sources":{}}
for key,url in SOURCES.items():
 request=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; BelgiumDataAtlas/1.0)"})
 with urllib.request.urlopen(request,timeout=120) as response:
  payload=response.read()
 item={"url":url,"bytes":len(payload),"contentType":response.headers.get("Content-Type") if 'response' in locals() else None}
 if key.endswith("xlsx"):
  wb=load_workbook(io.BytesIO(payload),read_only=True,data_only=True)
  item["sheets"]=[]
  for ws in wb.worksheets:
   rows=list(ws.iter_rows(values_only=True))
   item["sheets"].append({
    "name":ws.title,"rows":len(rows),"columns":max((len(r) for r in rows),default=0),
    "preview":[list(r) for r in rows[:15]],
   })
 else:
  with zipfile.ZipFile(io.BytesIO(payload)) as archive:
   item["files"]=[]
   for name in archive.namelist():
    raw=archive.read(name)
    entry={"name":name,"bytes":len(raw)}
    if name.lower().endswith((".txt",".csv",".tsv")):
     text=raw.decode("utf-8-sig",errors="replace")
     lines=text.splitlines()
     delimiter="|" if lines and "|" in lines[0] else ";" if lines and ";" in lines[0] else "\t" if lines and "\t" in lines[0] else ","
     reader=csv.DictReader(io.StringIO(text),delimiter=delimiter)
     rows=list(reader)
     entry.update(delimiter=delimiter,rowCount=len(rows),columns=reader.fieldnames,preview=rows[:10])
     for col in reader.fieldnames or []:
      values=sorted({str(row.get(col,"")) for row in rows})
      if len(values)<=40: entry.setdefault("distinct",{})[col]=values
    item["files"].append(entry)
 report["sources"][key]=item
 print(key, json.dumps(item,ensure_ascii=False)[:5000])
(ROOT/"statbel-education-source-probe.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
