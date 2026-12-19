#!/usr/bin/env python3
"""Inspect official Statbel ADI 2024 workbook layouts in CI."""
import io, re, urllib.request, zipfile
from openpyxl import load_workbook

def sanitize_xlsx(payload):
    source=zipfile.ZipFile(io.BytesIO(payload))
    output=io.BytesIO()
    with zipfile.ZipFile(output,"w",zipfile.ZIP_DEFLATED) as target:
        for item in source.infolist():
            data=source.read(item.filename)
            if item.filename=="docProps/core.xml":
                data=b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"/>'
            target.writestr(item,data)
    source.close()
    return output.getvalue()

URLS={
 "ADI_T1":"https://statbel.fgov.be/sites/default/files/files/documents/DataLab/ADI/ADI_T1_STATBEL_NL.xlsx",
 "ADI_T2":"https://statbel.fgov.be/sites/default/files/files/documents/DataLab/ADI/ADI_T2_STATBEL_NL.xlsx",
 "OPEN_DATA":"https://statbel.fgov.be/sites/default/files/files/opendata/TF_SOC_ADI_MUNTY/TF_SOC_ADI_MUNTY.xlsx",
}
for label,url in URLS.items():
 req=urllib.request.Request(url,headers={"User-Agent":"BelgiumInsight-ADI-probe/1.0"})
 with urllib.request.urlopen(req,timeout=120) as response:
  payload=response.read()
  print(f"\n=== {label} HTTP {response.status} bytes={len(payload):,} url={response.geturl()} ===")
 wb=load_workbook(io.BytesIO(sanitize_xlsx(payload)),read_only=True,data_only=True)
 print("SHEETS",wb.sheetnames)
 for sheet in wb.worksheets:
  print(f"SHEET {sheet.title!r} rows={sheet.max_row} cols={sheet.max_column}")
  for row in sheet.iter_rows(min_row=1,max_row=min(sheet.max_row or 1,18),max_col=min(sheet.max_column or 1,16),values_only=True):
   vals=list(row)
   while vals and vals[-1] is None: vals.pop()
   if any(v is not None for v in vals): print(repr(vals))
 wb.close()

# Compare the 2024 municipality identifiers with the current 2025 municipality list.
import json
municipalities=json.loads((__import__("pathlib").Path(__file__).resolve().parents[1]/"src/data/generated/municipalities.json").read_text(encoding="utf-8"))
current={str(m["id"]).zfill(5):m["name"] for m in municipalities}

def summarize(sheet, label):
    header_row=None
    for row_number,row in enumerate(sheet.iter_rows(min_row=1,max_row=12,min_col=1,max_col=2,values_only=True),start=1):
        first=str(row[0]).replace("\\n"," ").strip().lower() if row[0] is not None else ""
        second=str(row[1]).strip().lower() if row[1] is not None else ""
        if first.startswith("nis") and second=="gemeente":
            header_row=row_number
            break
    if header_row is None: raise ValueError(f"NIS/Gemeente header not found in {label}")
    seen={}
    for row in sheet.iter_rows(min_row=header_row+1,min_col=1,max_col=2,values_only=True):
        value=row[0]
        if value is None: continue
        if isinstance(value,(int,float)) and float(value).is_integer(): nis=str(int(value)).zfill(5)
        else:
            raw=str(value).strip()
            if raw.endswith(".0"): raw=raw[:-2]
            nis=raw.zfill(5) if raw.isdigit() else raw
        name=str(row[1]).strip() if row[1] is not None else ""
        if nis and name: seen[nis]=name
    missing=sorted(set(current)-set(seen))
    extra=sorted(set(seen)-set(current))
    print(f"COVERAGE {label}: rows={len(seen)} current_matches={len(set(seen)&set(current))}/{len(current)} missing={len(missing)} extra={len(extra)}")
    print("MISSING CURRENT",[(x,current[x]) for x in missing])
    print("EXTRA SOURCE",[(x,seen[x]) for x in extra])
    print("SPECIAL",[(x,n) for x,n in seen.items() if "herstappe" in n.lower() or "tongeren" in n.lower() or "borgloon" in n.lower()])

# T1: three title/header rows; T2: four rows before the first municipality.
# Reload the small workbooks for the coverage comparison.
for label,url,sheet_name in [
 ("T1","https://statbel.fgov.be/sites/default/files/files/documents/DataLab/ADI/ADI_T1_STATBEL_NL.xlsx","2024"),
 ("T2","https://statbel.fgov.be/sites/default/files/files/documents/DataLab/ADI/ADI_T2_STATBEL_NL.xlsx","Mediaan"),
]:
 req=urllib.request.Request(url,headers={"User-Agent":"BelgiumInsight-ADI-coverage/1.0"})
 with urllib.request.urlopen(req,timeout=120) as response: data=response.read()
 wb=load_workbook(io.BytesIO(sanitize_xlsx(data)),read_only=True,data_only=True)
 summarize(wb[sheet_name],label)
 if label=="T1":
  sheet=wb["2024"]
  header=None
  for i,row in enumerate(sheet.iter_rows(min_row=1,max_row=12,values_only=True),start=1):
   if row[0] is not None and str(row[0]).replace("\\n"," ").strip().lower().startswith("nis"):
    header=i; break
  rows=list(sheet.iter_rows(min_row=header+1,values_only=True))
  valid=[row for row in rows if row[0] is not None and isinstance(row[0],(int,float))]
  shares=[float(row[2]) for row in valid if row[2] is not None]
  print(f"QUALITY 2024: municipalities={len(valid)} warnings_10_to_15={sum(0.10<=x<=0.15 for x in shares)} over_15={sum(x>0.15 for x in shares)} max_not_in_scope={max(shares) if shares else None}")
  meta=wb["Metadata - Indicatoren"]
  print("ADI 2024 BENCHMARK ROWS", [list(row) for row in meta.iter_rows(values_only=True) if row and row[0]==2024])
  threshold=wb["Metadata - Drempel"]
  print("ADI 2024 POVERTY THRESHOLD", [list(row) for row in threshold.iter_rows(values_only=True) if row and row[0]==2024])
 wb.close()

# The open-data workbook is the compact long-form source for the annual municipal series.
open_url=URLS["OPEN_DATA"]
req=urllib.request.Request(open_url,headers={"User-Agent":"BelgiumInsight-ADI-open-data/1.0"})
with urllib.request.urlopen(req,timeout=120) as response: payload=response.read()
wb=load_workbook(io.BytesIO(sanitize_xlsx(payload)),read_only=True,data_only=True)
sheet=wb["TF_SOC_ADI_MUNTY"]
headers=next(sheet.iter_rows(min_row=1,max_row=1,max_col=16,values_only=True))
cols={str(value).strip():index for index,value in enumerate(headers) if value is not None}
groups={}
for row in sheet.iter_rows(min_row=2,max_col=16,values_only=True):
    if row[0] is None: break
    year=int(row[cols["CD_YEAR"]])
    if year<2020 or year>2024: continue
    nis=str(row[cols["CD_MUNTY_REFNIS"]]).strip().zfill(5)
    groups.setdefault(year,[]).append({
      "nis":nis,"name":str(row[cols["TX_MUNTY_DESCR_NL"]]),
      "notEligible":float(row[cols["MS_PERC_NOT_ELIGIBLE"]] or 0),
      "internationalEmployment":float(row[cols["MS_PERC_IOE_HH"]] or 0),
    })
for year,records in sorted(groups.items()):
    codes={r["nis"] for r in records}
    missing=sorted(set(current)-codes)
    warning_missing=sum(10<=r["notEligible"]<=15 for r in records)
    warning_international=sum(10<=r["internationalEmployment"]<=15 for r in records)
    suppressed=sum(r["notEligible"]>15 or r["internationalEmployment"]>15 for r in records)
    print(f"OPEN_DATA {year}: rows={len(records)} current_matches={len(codes & set(current))}/{len(current)} missing={missing} warning_missing={warning_missing} warning_international={warning_international} suppressed={suppressed}")
    print("OPEN_DATA SPECIAL",[(r["nis"],r["name"]) for r in records if "tongeren" in r["name"].lower() or "herstappe" in r["name"].lower()])
    print("OPEN_DATA WARNINGS",[(r["nis"],r["name"],r["notEligible"],r["internationalEmployment"]) for r in records if (10<=r["notEligible"]<=15 or 10<=r["internationalEmployment"]<=15) and not (r["notEligible"]>15 or r["internationalEmployment"]>15)])
    print("OPEN_DATA SUPPRESSED",[(r["nis"],r["name"],r["notEligible"],r["internationalEmployment"]) for r in records if r["notEligible"]>15 or r["internationalEmployment"]>15])
wb.close()
