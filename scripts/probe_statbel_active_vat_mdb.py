#!/usr/bin/env python3
"""Validate historical Statbel VAT municipality codes against the current 565 municipalities."""
from __future__ import annotations
import csv, io, json, subprocess, tempfile, urllib.request, zipfile
from collections import Counter
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
YEARS=(2025,)
BASE="https://statbel.fgov.be/sites/default/files/files/opendata/btw-plichtige/rechtsvorm/"

MAP_2018_TO_2019={}
for new,olds in {
 "45068":["45017","45057"],"44085":["44072","44080","44036"],"72042":["72040","71047"],
 "72043":["72025","72029"],"12041":["12030","12034"],"44083":["44011","44049"],"44084":["44001","44029"],
}.items():
 for old in olds: MAP_2018_TO_2019[old]=new
MAP_2018_TO_2019.update({
 "55022":"58001","56011":"58002","56085":"58003","56087":"58004","52063":"55085",
 "52043":"55086","55010":"51067","55039":"51068","55023":"51069","54007":"57096","54010":"57097",
})
MAP_2019_TO_2025={}
for new,olds in {
 "11002":["11002","11007"],"23106":["23023","23024","23032"],"37021":["37012","37018"],
 "37022":["37007","37015"],"44086":["44012","44048"],"44087":["44034","44073"],
 "44088":["44040","44043"],"46029":["46014","44045"],"46030":["46003","46013","11056"],
 "71071":["71069","71057"],"71072":["71022","73040"],"73110":["73006","73032"],
 "73111":["73009","73083"],"82039":["82003","82005"],
}.items():
 for old in olds: MAP_2019_TO_2025[old]=new

def mapped(code,year):
 if year<=2018: code=MAP_2018_TO_2019.get(code,code)
 if year<=2024: code=MAP_2019_TO_2025.get(code,code)
 return code

def export_rows(db,table):
 out=subprocess.run(["mdb-export","-d","|",str(db),table],text=True,capture_output=True,check=True).stdout
 return list(csv.DictReader(io.StringIO(out),delimiter="|"))

municipalities=json.loads((ROOT/"src/data/generated/municipalities.json").read_text(encoding="utf-8"))
current={str(m["id"]).zfill(5) for m in municipalities}
if len(current)!=565: raise RuntimeError(f"Expected 565 current municipalities, got {len(current)}")
report={"currentMunicipalityCount":len(current),"years":{}}

with tempfile.TemporaryDirectory() as tmp:
 tmp=Path(tmp)
 for year in YEARS:
  url=BASE+"TF_VAT_NACE_MDB_Nace2008_2025.zip" if year==2025 else BASE+f"TF_VAT_NACE_MDB_{year}.zip"
  req=urllib.request.Request(url,headers={"User-Agent":"BelgiumDataAtlas/1.0"})
  with urllib.request.urlopen(req,timeout=120) as response: payload=response.read()
  with zipfile.ZipFile(io.BytesIO(payload)) as archive:
   name=next(n for n in archive.namelist() if n.lower().endswith(".mdb"))
   db=tmp/name; db.write_bytes(archive.read(name))
  tables=subprocess.run(["mdb-tables","-1",str(db)],text=True,capture_output=True,check=True).stdout.splitlines()
  data_table=next(n for n in tables if n.lower().startswith("tf_vat_nace_"))
  data=export_rows(db,data_table)
  dimension=export_rows(db,"TD_MUNTY_REFNIS")
  dim_by_code={row["CD_REFNIS"].strip().zfill(5):row for row in dimension if row.get("CD_REFNIS","").strip()}
  dim_codes=set(dim_by_code)
  totals=defaultdict(int)
  special_totals=defaultdict(int)
  source_codes=set()
  for row in data:
   code=row["CD_REFNIS"].strip().zfill(5)
   source_codes.add(code)
   if code in dim_codes:
    value=float(row["MS_NUM_VAT"] or 0)
    if value<0 or not value.is_integer(): raise RuntimeError(f"Invalid active count: {row}")
    target=mapped(code,year)
    if target in current: totals[target]+=int(value)
    else: special_totals[code]+=int(value)
  mapped_ids=set(totals)
  missing=sorted(current-mapped_ids)
  unexpected=sorted(mapped_ids-current)
  report["years"][str(year)]={
   "url":url,"archiveBytes":len(payload),"mdbFile":name,"table":data_table,
   "dataRows":len(data),"dimensionRowCount":len(dimension),
   "dimensionLevelCounts":dict(Counter(str(row.get("CD_LVL_BASE","")) for row in dimension)),
   "sourceMunicipalityCodeCount":len(dim_codes-{"-----","XXXXX"}),
   "sourceCodeCount":len(source_codes),"sourceCodesWithoutMunicipalityDimension":sorted(source_codes-dim_codes),
   "mappedCurrentMunicipalityCount":len(mapped_ids),"missingCurrentMunicipalityCodes":missing,
   "unexpectedMappedCodes":unexpected,
   "specialCodeRows":{code:dim_by_code.get(code) for code in ("-----","XXXXX") if code in dim_by_code},
   "specialCodeActiveUnitCounts":dict(special_totals),
   "duplicateTargetCodesFromHistoricalMergers":{
    target:[code for code in dim_codes if mapped(code,year)==target]
    for target in current if sum(1 for code in dim_codes if mapped(code,year)==target)>1
   },
   "sumActiveUnitsMappedMunicipalities":sum(totals.values()),
   "sampleCurrentTotals":dict(list(sorted(totals.items()))[:5]),
   "mappedTotalMatches565":len(totals)==565 and not missing and not unexpected,
  }
  print(year, "source municipalities",len(dim_codes),"mapped",len(mapped_ids),"missing",len(missing),"unexpected",len(unexpected))
(ROOT/"statbel-active-vat-mdb-probe.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
