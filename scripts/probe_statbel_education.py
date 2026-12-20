#!/usr/bin/env python3
"""Inspect Statbel Census 2021 municipal educational-attainment sources."""
from __future__ import annotations
import csv, io, json, urllib.request, zipfile
from html.parser import HTMLParser
from pathlib import Path
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 "municipality_25_64_xlsx":"https://statbel.fgov.be/sites/default/files/files/documents/Census2021/T01_EDU4_BE_2564_NL.XLSX",
 "statistical_sector_txt_zip":"https://statbel.fgov.be/sites/default/files/files/opendata/TF_CENSUS_2021/TF_CENSUS_2021_S11.zip",
 "lifelong_learning_xlsx":"https://statbel.fgov.be/sites/default/files/files/documents/Werk%20%26%20opleiding/9.3%20Opleidingen%20onderwijs/9.3.6%20Levenslang%20leren/LLL_nl.xlsx",
 "early_school_leavers_xlsx":"https://statbel.fgov.be/sites/default/files/files/documents/Werk%20%26%20opleiding/9.3%20Opleidingen%20onderwijs/9.3.3%20Vroegtijdige%20schoolverlaters/LFS_Early_leavers_Statbel_NL.xlsx",
 "neet_xlsx":"https://statbel.fgov.be/sites/default/files/files/documents/Werk%20%26%20opleiding/9.3%20Opleidingen%20onderwijs/NEET/LFS_NEET_Statbel_NL.xlsx",
 "early_school_leavers_page":"https://statbel.fgov.be/nl/themas/werk-opleiding/opleidingen-en-onderwijs/vroegtijdige-schoolverlaters",
 "neet_page":"https://statbel.fgov.be/nl/themas/werk-opleiding/opleidingen-en-onderwijs/neet",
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
   sheet_info={
    "name":ws.title,"rows":len(rows),"columns":max((len(r) for r in rows),default=0),
    "preview":[list(r) for r in rows[:15]],
   }
   if ws.title.startswith("CENSUS_T01_"):
    current_code=None
    current_name=None
    total_rows=[]
    for row in rows:
     if row and row[0] is not None and str(row[0]).strip():
      current_code=str(row[0]).strip().zfill(5)
      current_name=str(row[1]).strip() if len(row)>1 and row[1] is not None else ""
     if len(row)>2 and str(row[2]).strip().lower()=="totaal" and current_code:
      total_rows.append({
       "code":current_code,"name":current_name,
       "low":row[3],"lowerSecondary":row[4],"upperSecondary":row[5],
       "higher":row[6],"unknown":row[7],"total":row[8],
      })
    municipality_rows=[
     r for r in total_rows
     if not (r["name"]=="België" or r["name"].endswith("Gewest")
             or r["name"].startswith("Provincie ")
             or r["name"].startswith("Arrondissement "))
    ]
    sheet_info["totalGeographyRows"]=len(total_rows)
    sheet_info["geographyCodeCount"]=len({r["code"] for r in total_rows})
    sheet_info["municipalityCount"]=len(municipality_rows)
    sheet_info["municipalityCodeRows"]=municipality_rows[:10]
    sheet_info["municipalityLastRows"]=municipality_rows[-5:]
    sheet_info["allCodes"]=sorted({r["code"] for r in total_rows})
   if key=="lifelong_learning_xlsx":
    sheet_info["regionalRows"]=[
     {"row":index,"values":list(row)} for index,row in enumerate(rows)
     if any(term in " ".join(str(value) for value in row).lower()
            for term in ("vlaams gewest","waals gewest","brussels hoofdstedelijk gewest","regio verblijfplaats"))
    ]
    sheet_info["regionalContexts"]=[
     {"row":index,"context":[list(item) for item in rows[max(0,index-4):min(len(rows),index+3)] ]}
     for index,row in enumerate(rows)
     if any(term in " ".join(str(value) for value in row).lower()
            for term in ("vlaams gewest","waals gewest","brussels hoofdstedelijk gewest"))
    ]
   item["sheets"].append(sheet_info)
 elif key.endswith("zip"):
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
 else:
  class LinkParser(HTMLParser):
   def __init__(self):
    super().__init__(); self.links=[]; self.current=None
   def handle_starttag(self,tag,attrs):
    if tag.lower()=="a" and dict(attrs).get("href"):
     self.current={"href":dict(attrs)["href"],"text":""}
   def handle_data(self,data):
    if self.current is not None: self.current["text"]+=data.strip()+" "
   def handle_endtag(self,tag):
    if tag.lower()=="a" and self.current is not None:
     self.links.append(self.current); self.current=None
  parser=LinkParser(); parser.feed(payload.decode("utf-8",errors="replace"))
  item["links"]=[link for link in parser.links if any(term in (link["href"]+" "+link["text"]).lower() for term in ("eak","school","onderwijs","xlsx","xls","csv"))]
 report["sources"][key]=item
 print(key, json.dumps(item,ensure_ascii=False)[:5000])
(ROOT/"statbel-education-source-probe.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
