#!/usr/bin/env python3
"""Import Statbel's 2020–2024 administrative disposable-income (ADI) series.

The source is administrative and includes quality flags. Values above Statbel's
15% publication threshold are deliberately suppressed even if present in the
raw open-data file. Herstappe is combined with Tongeren-Borgloon by Statbel.
"""
from __future__ import annotations
import io, json, math, re, urllib.request, zipfile
from pathlib import Path
from typing import Any
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
OPEN_DATA_URL="https://statbel.fgov.be/sites/default/files/files/opendata/TF_SOC_ADI_MUNTY/TF_SOC_ADI_MUNTY.xlsx"
BENCHMARK_URL="https://statbel.fgov.be/sites/default/files/files/documents/DataLab/ADI/ADI_T1_STATBEL_NL.xlsx"
SOURCE_PAGE="https://statbel.fgov.be/nl/themas/datalab/administratief-beschikbaar-inkomen"
MUNICIPALITIES_PATH=ROOT/"src/data/generated/municipalities.json"
ELECTIONS_PATH=ROOT/"src/data/generated/elections-2024-european-regional.json"
OUTPUT_PATH=ROOT/"src/data/generated/statbel-adi-2020-2024.json"
YEARS=range(2020,2025)
HERSTAPPE_ID="73028"
TONGEREN_BORGL0ON_ID="73111"

def request_bytes(url: str)->bytes:
    req=urllib.request.Request(url,headers={"User-Agent":"BelgiumInsight-ADI-import/1.0"})
    with urllib.request.urlopen(req,timeout=120) as response:
        payload=response.read()
        if response.status!=200 or len(payload)<10_000:
            raise ValueError(f"Unexpected Statbel response for {url}: HTTP {response.status}, {len(payload)} bytes")
        return payload

def sanitize_xlsx(payload: bytes)->bytes:
    """Replace Statbel's date-only core modified property with valid empty metadata."""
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

def nis_code(value: Any)->str:
    if isinstance(value,(int,float)) and float(value).is_integer(): return str(int(value)).zfill(5)
    raw=str(value).strip()
    if raw.endswith(".0") and raw[:-2].isdigit(): raw=raw[:-2]
    return raw.zfill(5) if raw.isdigit() else raw

def numeric(value: Any)->float|int|None:
    if value is None or value=="": return None
    if isinstance(value,bool): return None
    if isinstance(value,(int,float)):
        n=float(value)
        if not math.isfinite(n): return None
        return int(n) if n.is_integer() else n
    try: n=float(str(value).replace(",",".").strip())
    except (TypeError,ValueError): return None
    return int(n) if n.is_integer() else n

def quality_status(not_eligible: float, international: float)->str:
    if not_eligible>15 or international>15: return "suppressed"
    if not_eligible>=10 or international>=10: return "warning"
    return "ok"

def load_benchmarks()->tuple[list[dict[str,Any]],int]:
    wb=load_workbook(io.BytesIO(sanitize_xlsx(request_bytes(BENCHMARK_URL))),read_only=True,data_only=True)
    sheet=wb["Metadata - Indicatoren"]
    header_row=None
    headers=[]
    for i,row in enumerate(sheet.iter_rows(min_row=1,max_row=15,values_only=True),start=1):
        values=[str(v).replace("\n"," ").strip() if v is not None else "" for v in row]
        if values and values[0]=="Inkomstenjaar" and len(values)>1 and values[1].startswith("NIS"):
            header_row=i; headers=values; break
    if header_row is None: raise ValueError("ADI benchmark metadata header not found")
    col={name:index for index,name in enumerate(headers)}
    benchmarks=[]
    for row in sheet.iter_rows(min_row=header_row+1,values_only=True):
        if not row or row[0]!=2024: continue
        nis=nis_code(row[col["NIS code"]])
        name=str(row[col["Administratieve Eenheid"]]).strip()
        raw_missing=float(row[col["% personen niet in aanmerking"]] or 0)
        benchmarks.append({
          "nisCode":nis,"name":name,"notEligibleShare":round(raw_missing*100,3),
          "personsInScope":int(row[col["Aantal personen in aanmerking"]]),
          "q1":numeric(row[col["Bovengrens 1ste kwartiel"]]),
          "medianIncome":numeric(row[col["Mediaan"]]),
          "q3":numeric(row[col["Bovengrens 3de kwartiel"]]),
          "interquartileRange":numeric(row[col["Interkwartiel afstand"]]),
          "administrativePovertyRisk":round(float(row[col["Administratief armoederisico"]])*100,3),
          "benchmarkOnly":True,
        })
    threshold_sheet=wb["Metadata - Drempel"]
    threshold=None
    for row in threshold_sheet.iter_rows(values_only=True):
        if row and row[0]==2024:
            threshold=int(row[1]); break
    wb.close()
    if len(benchmarks)!=15: raise ValueError(f"Expected 15 official ADI benchmark rows for 2024, found {len(benchmarks)}")
    if threshold!=18397: raise ValueError(f"Unexpected 2024 administrative poverty threshold: {threshold}")
    return benchmarks,threshold

def main()->None:
    municipalities=json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    current={str(m["id"]).zfill(5):m for m in municipalities}
    if len(current)!=565: raise ValueError("Expected 565 current municipalities")
    elections=json.loads(ELECTIONS_PATH.read_text(encoding="utf-8"))["municipalities"]
    german_ids=sorted(row["id"] for row in elections if row.get("germanCommunity"))
    if len(german_ids)!=9: raise ValueError(f"Expected nine German-speaking Community municipalities, found {len(german_ids)}")

    wb=load_workbook(io.BytesIO(sanitize_xlsx(request_bytes(OPEN_DATA_URL))),read_only=True,data_only=True)
    sheet=wb["TF_SOC_ADI_MUNTY"]
    headers=next(sheet.iter_rows(min_row=1,max_row=1,max_col=30,values_only=True))
    col={str(value).strip():index for index,value in enumerate(headers) if value is not None}
    required=("CD_YEAR","CD_MUNTY_REFNIS","MS_NBR_ELIGIBLE","MS_NBR_NOT_ELIGIBLE","MS_PERC_NOT_ELIGIBLE","MS_PERC_IOE_HH","MS_Q1","MS_MEDIAN","MS_Q3","MS_INT_QUART_DIFF","MS_ADMIN_AROP","TX_MUNTY_DESCR_NL")
    if any(key not in col for key in required): raise ValueError(f"Missing required ADI open-data columns: {required}")
    records=[]
    seen=set()
    for row in sheet.iter_rows(min_row=2,max_col=max(col.values())+1,values_only=True):
        if row[0] is None: break
        year=int(row[col["CD_YEAR"]])
        if year not in YEARS: continue
        nis=nis_code(row[col["CD_MUNTY_REFNIS"]])
        if nis not in current: raise ValueError(f"Unexpected ADI municipality NIS code {nis}")
        if (year,nis) in seen: raise ValueError(f"Duplicate ADI record for {year}/{nis}")
        seen.add((year,nis))
        not_eligible=float(row[col["MS_PERC_NOT_ELIGIBLE"]] or 0)
        international=float(row[col["MS_PERC_IOE_HH"]] or 0)
        status=quality_status(not_eligible,international)
        record={
          "year":year,"municipalityId":nis,"municipalityName":str(row[col["TX_MUNTY_DESCR_NL"]]).strip(),
          "eligiblePopulation":numeric(row[col["MS_NBR_ELIGIBLE"]]),
          "notEligiblePopulation":numeric(row[col["MS_NBR_NOT_ELIGIBLE"]]),
          "notEligibleShare":not_eligible,
          "internationalEmploymentImputationShare":international,
          "qualityStatus":status,
          "medianIncome":numeric(row[col["MS_MEDIAN"]]) if status!="suppressed" else None,
          "administrativePovertyRisk":numeric(row[col["MS_ADMIN_AROP"]]) if status!="suppressed" else None,
          "q1":numeric(row[col["MS_Q1"]]) if status!="suppressed" else None,
          "q3":numeric(row[col["MS_Q3"]]) if status!="suppressed" else None,
          "interquartileRange":numeric(row[col["MS_INT_QUART_DIFF"]]) if status!="suppressed" else None,
          "includesHerstappe":nis==TONGEREN_BORGL0ON_ID,
        }
        if record["eligiblePopulation"] is None or record["medianIncome"] is None and status!="suppressed":
            raise ValueError(f"Missing ADI population/median for publishable row {year}/{nis}")
        if status!="suppressed" and (record["administrativePovertyRisk"] is None or record["q1"] is None or record["q3"] is None):
            raise ValueError(f"Missing ADI poverty/quartile value for publishable row {year}/{nis}")
        records.append(record)
    wb.close()

    expected_ids=set(current)-{HERSTAPPE_ID}
    for year in YEARS:
        year_rows=[r for r in records if r["year"]==year]
        ids={r["municipalityId"] for r in year_rows}
        if len(year_rows)!=564 or ids!=expected_ids:
            raise ValueError(f"ADI {year} coverage mismatch: rows={len(year_rows)}, missing={sorted(expected_ids-ids)}, extra={sorted(ids-expected_ids)}")
        if not any(r["municipalityId"]==TONGEREN_BORGL0ON_ID and r["includesHerstappe"] for r in year_rows):
            raise ValueError(f"Missing combined Tongeren-Borgloon/Herstappe record for {year}")
    benchmarks,poverty_threshold=load_benchmarks()
    result={
      "metadata":{
        "datasetId":"statbel-adi-2020-2024","source":"Statbel DataLab","sourcePage":SOURCE_PAGE,
        "referenceYears":list(YEARS),"populationReferenceDate":"1 januari van het jaar na het inkomstenjaar",
        "municipalCoverage":564,"currentMunicipalityCount":565,"notSeparatelyPublishedMunicipalityIds":[HERSTAPPE_ID],
        "combinedMunicipalityId":TONGEREN_BORGL0ON_ID,"germanCommunityMunicipalityIds":german_ids,
        "administrativePovertyThreshold2024":poverty_threshold,
        "qualityRules":{
          "notEligibleShare":"Percentage of people excluded because the equivalent ADI is missing, zero, below the minimum threshold or based only on simulated components.",
          "internationalEmploymentImputationShare":"Percentage of the population whose equivalent ADI is imputed because of international employment.",
          "publishBelowPercent":10,"warningFromPercent":10,"warningThroughPercent":15,"suppressAbovePercent":15,
          "suppressedValuesAreNull":True,
        },
        "definitions":{
          "medianIncome":"Median equivalent administrative disposable income per person, adjusted for household composition using the SILC equivalence scale.",
          "administrativePovertyRisk":"Percentage of people whose equivalent administrative disposable income is below 60% of the national median equivalent ADI.",
          "equivalenceScale":"1 for the reference person, 0.5 for each additional household member aged 14 or over, and 0.3 for each child aged 13 or under.",
          "limitations":"ADI includes taxable, non-taxable and selected simulated income, but does not capture every SILC income component. It is not a perfect SILC replacement. Median, quartiles and administrative poverty risk are suitable; sums, averages, Gini and S80/S20 are not.",
          "historicalComparability":"Only 2020–2024 is included. Statbel says 2015–2019 is lower quality and not comparable with 2020 onward.",
          "geography":"Statbel combines Herstappe with Tongeren-Borgloon. No separate Herstappe figure is published.",
          "benchmarkUsage":"Belgium, region, province and German-speaking Community ADI values are benchmarks only. Official national, regional and provincial poverty-risk statistics remain SILC-based.",
          "communityCoverage":"A direct German-speaking Community benchmark is available. No separate Flemish or French Community benchmark is provided.",
        },
        "recordCount":len(records),
      },
      "records":records,
      "benchmarks":benchmarks,
    }
    OUTPUT_PATH.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print(f"Imported {len(records):,} ADI municipality-year records for 2020–2024.")
    for year in YEARS:
        rows=[r for r in records if r["year"]==year]
        print(f"{year}: {len(rows)} records; warnings={sum(r['qualityStatus']=='warning' for r in rows)}; suppressed={sum(r['qualityStatus']=='suppressed' for r in rows)}")
    print(f"Benchmark rows: {len(benchmarks)}; 2024 poverty threshold: €{poverty_threshold:,}")
    print(f"Output: {OUTPUT_PATH.relative_to(ROOT)} ({OUTPUT_PATH.stat().st_size:,} bytes)")

if __name__=="__main__": main()
