#!/usr/bin/env python3
"""Import and reconcile Statbel's official 2024 fiscal-income aggregates."""
from __future__ import annotations
import io, json, math, urllib.request
from pathlib import Path
from typing import Any
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
SOURCE_FILE="https://statbel.fgov.be/sites/default/files/files/documents/Huishoudens/10.9%20Fiscale%20inkomens/fisc2024_C_NL.xlsx"
SOURCE_PAGE="https://statbel.fgov.be/nl/themas/huishoudens/fiscale-inkomens"
MUNICIPALITIES_PATH=ROOT/"src/data/generated/municipalities.json"
INCOME_PATH=ROOT/"src/data/generated/statbel-fiscal-income-2024.json"
ELECTIONS_PATH=ROOT/"src/data/generated/elections-2024-european-regional.json"
OUTPUT_PATH=ROOT/"src/data/generated/statbel-fiscal-income-aggregates-2024.json"
REGIONS={"Vlaams Gewest":"Vlaanderen","Waals Gewest":"Wallonië","Brussels Hoofdstedelijk Gewest":"Brussel"}
FIELDS=("zeroIncomeDeclarations","taxableDeclarations","residentPopulation","totalNetTaxableIncome","averageNetTaxableIncomePerDeclaration","medianNetTaxableIncomePerDeclaration","averageNetTaxableIncomePerResident","wealthIndex")

def code(value: Any)->str|None:
    if value is None: return None
    if isinstance(value,(int,float)) and float(value).is_integer(): return str(int(value)).zfill(5)
    raw=str(value).strip()
    if raw.endswith(".0") and raw[:-2].isdigit(): raw=raw[:-2]
    return raw.zfill(5) if raw.isdigit() else None

def number(value: Any)->float|int|None:
    if value is None or value=="": return None
    if isinstance(value,bool): return None
    if isinstance(value,(int,float)):
        n=float(value)
        if not math.isfinite(n): return None
        return int(n) if n.is_integer() else n
    try: n=float(str(value).replace(",",".").strip())
    except (TypeError,ValueError): return None
    return int(n) if n.is_integer() else n

def close(actual: float, expected: float, tolerance: float, label: str)->None:
    if abs(actual-expected)>tolerance:
        raise ValueError(f"{label}: {actual} does not match expected {expected} (tolerance {tolerance})")

def read_record(row: tuple[Any,...], col: dict[str,int], name: str, nis: str)->dict[str,Any]:
    def n(key: str)->float|int|None:
        return number(row[col[key]] if len(row)>col[key] else None)
    record={
      "name":name,"nisCode":nis,
      "zeroIncomeDeclarations":n("Aantal aangiften met nul netto belastbaar inkomen"),
      "taxableDeclarations":n("Totaal"),
      "residentPopulation":n("Aantal inwoners"),
      "totalNetTaxableIncome":n("Totaal netto belastbaar inkomen"),
      "averageNetTaxableIncomePerDeclaration":n("Gemiddeld inkomen per aangifte"),
      "medianNetTaxableIncomePerDeclaration":n("Mediaan inkomen per aangifte"),
      "averageNetTaxableIncomePerResident":n("Gemiddeld inkomen per inwoner"),
      "wealthIndex":n("Welvaartsindex"),
    }
    if any(record[k] is None for k in FIELDS):
        raise ValueError(f"Missing fiscal-income field in aggregate {name}")
    record["totalDeclarations"]=int(record["zeroIncomeDeclarations"])+int(record["taxableDeclarations"])
    return record

def sum_fields(rows: list[dict[str,Any]])->dict[str,float]:
    return {
      "zeroIncomeDeclarations":sum(float(row["zeroIncomeDeclarations"]) for row in rows),
      "taxableDeclarations":sum(float(row.get("taxableDeclarations",row.get("taxDeclarations",0))) for row in rows),
      "residentPopulation":sum(float(row["residentPopulation"]) for row in rows),
      "totalNetTaxableIncome":sum(float(row["totalNetTaxableIncome"]) for row in rows),
    }

def validate_aggregate(record: dict[str,Any], members: list[dict[str,Any]], belgium_average: float, label: str)->None:
    sums=sum_fields(members)
    for field,expected in sums.items():
        tolerance=0.02 if field=="totalNetTaxableIncome" else 0
        close(float(record[field]),expected,tolerance,f"{label} {field} vs municipal sum")
    average=float(record["totalNetTaxableIncome"])/float(record["residentPopulation"])
    close(float(record["averageNetTaxableIncomePerResident"]),average,0.02,f"{label} average per resident")
    index=average/belgium_average*100
    close(float(record["wealthIndex"]),index,0.02,f"{label} wealth index")
    per_declaration=float(record["totalNetTaxableIncome"])/float(record["taxableDeclarations"])
    close(float(record["averageNetTaxableIncomePerDeclaration"]),per_declaration,0.02,f"{label} average per taxable declaration")

def main()->None:
    municipalities=json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    by_id={str(m["id"]).zfill(5):m for m in municipalities}
    income=json.loads(INCOME_PATH.read_text(encoding="utf-8"))["municipalities"]
    income_by_id={row["id"]:row for row in income}
    if len(by_id)!=565 or set(by_id)!=set(income_by_id):
        raise ValueError("Fiscal-income source must cover exactly the current 565 municipalities")
    election_data=json.loads(ELECTIONS_PATH.read_text(encoding="utf-8"))["municipalities"]
    german_ids=sorted(row["id"] for row in election_data if row.get("germanCommunity"))
    if len(german_ids)!=9:
        raise ValueError(f"Expected nine German-speaking Community municipalities, found {len(german_ids)}")

    req=urllib.request.Request(SOURCE_FILE,headers={"User-Agent":"BelgiumInsight-income-aggregation/1.0"})
    with urllib.request.urlopen(req,timeout=90) as response:
        payload=response.read()
        if response.status!=200 or len(payload)<10_000: raise ValueError("Unexpected Statbel fiscal-income workbook response")
    wb=load_workbook(io.BytesIO(payload),read_only=True,data_only=True)
    if "Totaal" not in wb.sheetnames: raise ValueError(f"Missing Totaal sheet: {wb.sheetnames}")
    sheet=wb["Totaal"]
    header_index=None
    headers=[]
    for i,row in enumerate(sheet.iter_rows(values_only=True),start=1):
        values=[str(v).strip() if v is not None else "" for v in row]
        if "NIS code" in values and "Welvaartsindex" in values:
            header_index=i; headers=values; break
    if header_index is None: raise ValueError("Could not locate NIS code / Welvaartsindex header")
    names=("Administratieve Eenheid","NIS code","Aantal aangiften met nul netto belastbaar inkomen","Totaal","Aantal inwoners","Totaal netto belastbaar inkomen","Gemiddeld inkomen per aangifte","Mediaan inkomen per aangifte","Gemiddeld inkomen per inwoner","Welvaartsindex")
    col={name:headers.index(name) for name in names}
    rows_by_name={}
    for row in sheet.iter_rows(min_row=header_index+1,values_only=True):
        nis=code(row[col["NIS code"]] if len(row)>col["NIS code"] else None)
        name=str(row[col["Administratieve Eenheid"]]).strip() if len(row)>col["Administratieve Eenheid"] and row[col["Administratieve Eenheid"]] is not None else ""
        if nis and name:
            if name in rows_by_name: raise ValueError(f"Duplicate administrative aggregate name: {name}")
            rows_by_name[name]=(nis,row)

    def get(name: str)->dict[str,Any]:
        if name not in rows_by_name: raise ValueError(f"Missing official Statbel aggregate row: {name}")
        nis,row=rows_by_name[name]
        return read_record(row,col,name,nis)

    belgium=get("België")
    belgium_average=float(belgium["averageNetTaxableIncomePerResident"])
    all_members=list(income_by_id.values())
    validate_aggregate(belgium,all_members,belgium_average,"Belgium")

    province_names=sorted({m["province"] for m in municipalities if m["region"]!="Brussel"})
    if len(province_names)!=10: raise ValueError(f"Expected ten provinces, found {province_names}")
    provinces=[]
    for province in province_names:
        record=get(f"Provincie {province}")
        members=[income_by_id[m["id"]] for m in municipalities if m["province"]==province]
        validate_aggregate(record,members,belgium_average,f"Province {province}")
        provinces.append(record)

    regions=[]
    for source_name,region in REGIONS.items():
        record=get(source_name)
        record["name"]=region
        members=[income_by_id[m["id"]] for m in municipalities if m["region"]==region]
        validate_aggregate(record,members,belgium_average,f"Region {region}")
        regions.append(record)

    community=get("Duitstalige Gemeenschap")
    community_members=[income_by_id[mid] for mid in german_ids]
    validate_aggregate(community,community_members,belgium_average,"German-speaking Community")

    result={
      "metadata":{
        "datasetId":"statbel-fiscal-income-aggregates-2024",
        "source":"Statbel",
        "sourcePage":SOURCE_PAGE,
        "sourceFile":SOURCE_FILE,
        "incomeYear":2024,
        "assessmentYear":2025,
        "residentPopulationReferenceDate":"2025-01-01",
        "definitions":{
          "averageNetTaxableIncomePerResident":"Total net taxable income divided by the official resident population on 1 January of the assessment year (1 January 2025).",
          "wealthIndex":"Average net taxable income per resident compared with Belgium (Belgium = 100).",
          "medianNetTaxableIncomePerDeclaration":"Median value per tax declaration; it is not median income per resident.",
          "limitations":"Fiscal statistics cover taxable income subject to personal income tax. They exclude non-taxable income and are not disposable income or household wealth.",
          "communityCoverage":"The source provides a separate aggregate for the German-speaking Community only. It does not provide distinct Flemish or French Community aggregates; no values are inferred for those Communities or for Brussels.",
          "aggregation":"All additive municipal counts and total income reconcile to the directly published official aggregate rows. Per-resident averages are calculated from aggregate total income divided by aggregate resident population; the wealth index is recalculated against Belgium.",
          "declarationCounts":"The workbook's Totaal field is the count excluding the separately reported zero-income declarations. Total declarations equals Totaal plus zero-income declarations. Per-declaration averages are not used in the municipality context display.",
        },
        "municipalCoverage":565,
        "provinceCoverage":10,
        "regionCoverage":3,
        "germanCommunityMunicipalityIds":german_ids,
      },
      "belgium":belgium,
      "regions":regions,
      "provinces":provinces,
      "communities":[community],
    }
    OUTPUT_PATH.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print("Validated 565 municipalities against Belgium, 10 provinces, 3 regions and the German-speaking Community.")
    print(f"Output: {OUTPUT_PATH.relative_to(ROOT)} ({OUTPUT_PATH.stat().st_size:,} bytes)")
    wb.close()

if __name__=="__main__": main()
