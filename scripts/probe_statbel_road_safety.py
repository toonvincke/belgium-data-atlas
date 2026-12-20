#!/usr/bin/env python3
"""Inspect Statbel's annual road-accident and serious-victim rates per 100 km."""
from __future__ import annotations
import io, json, urllib.request
from pathlib import Path
from openpyxl import load_workbook

SOURCES={
 "accidents":"https://statbel.fgov.be/sites/default/files/files/documents/mobiliteit/1.1%20Verkeer/1.1.1%20Verkeersongevallen%20en%20-slachtoffers/Accidents_Reg_Prov_100%20km_STATBEL-NL.xlsx",
 "victims":"https://statbel.fgov.be/sites/default/files/files/documents/mobiliteit/1.1%20Verkeer/1.1.1%20Verkeersongevallen%20en%20-slachtoffers/Victim_Acc_Reg_Prov_100%20km_STATBEL-NL.xlsx",
}
report={"sources":{}}
for key,url in SOURCES.items():
 request=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; BelgiumDataAtlas/1.0)"})
 with urllib.request.urlopen(request,timeout=120) as response:
  payload=response.read()
  headers=dict(response.headers.items())
 item={"url":url,"bytes":len(payload),"headers":headers,"sheets":[]}
 if len(payload)<10000: raise RuntimeError(f"Unexpected Statbel response for {key}: {payload[:200]!r}")
 wb=load_workbook(io.BytesIO(payload),read_only=True,data_only=True)
 for ws in wb.worksheets:
  rows=list(ws.iter_rows(values_only=True))
  item["sheets"].append({
   "name":ws.title,"rows":len(rows),"columns":max((len(row) for row in rows),default=0),
   "preview":[list(row) for row in rows[:25]],
   "tail":[list(row) for row in rows[-5:]],
  })
 report["sources"][key]=item
 print(key, json.dumps(item,ensure_ascii=False)[:6000])
Path("statbel-road-safety-probe.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
