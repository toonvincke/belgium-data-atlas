#!/usr/bin/env python3
"""Import Statbel's 1 January 2026 household counts to current municipalities."""
from __future__ import annotations
import argparse, io, json, urllib.request
from pathlib import Path
from typing import Any
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
SOURCE_URL = "https://statbel.fgov.be/sites/default/files/files/documents/bevolking/5.1%20Structuur%20van%20de%20bevolking/pop-typeHH_NLv2.xlsx"
SHEET_NAME = "2026"
FIELDS = ("totalHouseholds","privateHouseholds","singlePerson","marriedCouplesWithoutChildren","marriedCouplesWithChildren","unmarriedCouplesWithoutChildren","unmarriedCouplesWithChildren","singleParent","otherPrivate","collectiveHouseholds")
HEADERS = ("TOTAAL","0.Totaal private huishoudens","1.Alleenwonenden","2.Gehuwde koppels zonder thuiswonend kind","3.Gehuwde koppels met thuiswonend(e) kind(eren)","4.Niet-gehuwd samenwonende koppels zonder thuiswonend kind","5.Niet-gehuwd samenwonende koppels met thuiswonend(e) kind(eren)","6.Alleenstaande ouders","7.Andere types  huishoudens","8.Collectieve huishoudens")
REGIONS = {"Vlaams Gewest":"Vlaanderen","Waals Gewest":"Wallonië","Brussels Hoofdstedelijk Gewest":"Brussel"}

def nis_code(value: Any) -> str | None:
    if value is None or isinstance(value, bool): return None
    if isinstance(value, (int,float)):
        if not float(value).is_integer(): return None
        return str(int(value)).zfill(5)
    raw=str(value).strip()
    if raw.endswith(".0") and raw[:-2].isdigit(): raw=raw[:-2]
    return raw.zfill(5) if raw.isdigit() else None

def counts_from_row(row: tuple[Any,...]) -> dict[str,int]:
    result={}
    for i,field in enumerate(FIELDS,start=2):
        value=row[i] if i<len(row) else None
        if value is None or isinstance(value,bool) or not float(value).is_integer() or int(value)<0:
            raise ValueError(f"Invalid Statbel count {field}: {value!r}")
        result[field]=int(value)
    validate_counts(result,"source row")
    return result

def validate_counts(v: dict[str,int], label: str) -> None:
    private_types=sum(v[f] for f in FIELDS[2:9])
    if v["totalHouseholds"] != v["privateHouseholds"]+v["collectiveHouseholds"]:
        raise ValueError(f"{label}: total != private + collective")
    if v["privateHouseholds"] != private_types:
        raise ValueError(f"{label}: private total != sum of seven private types")

def sum_counts(rows: list[dict[str,Any]]) -> dict[str,int]:
    return {f:sum(r[f] for r in rows) for f in FIELDS}

def assert_equal(actual: dict[str,int], expected: dict[str,int], label: str) -> None:
    for f in FIELDS:
        if actual[f] != expected[f]:
            raise ValueError(f"{label}: {f} municipal sum {actual[f]:,} != official {expected[f]:,}")

def get_payload(path: str | None) -> bytes:
    if path: return Path(path).read_bytes()
    req=urllib.request.Request(SOURCE_URL,headers={"User-Agent":"BelgiumInsight/1.0 (Statbel open-data ingestion)"})
    with urllib.request.urlopen(req,timeout=120) as response:
        payload=response.read()
        if response.status != 200 or len(payload)<100_000: raise ValueError("Unexpected Statbel workbook response")
        return payload

def main() -> None:
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",help="Local XLSX path; downloads the official workbook if omitted.")
    parser.add_argument("--output",default=str(ROOT/"src/data/generated/statbel-households-2026.json"))
    args=parser.parse_args()
    municipalities=json.loads((ROOT/"src/data/generated/municipalities.json").read_text(encoding="utf-8"))
    by_id={str(m["id"]).zfill(5):m for m in municipalities}
    if len(by_id)!=565: raise ValueError(f"Expected 565 unique municipalities, found {len(by_id)}")
    wb=load_workbook(io.BytesIO(get_payload(args.input)),read_only=True,data_only=True)
    if SHEET_NAME not in wb.sheetnames: raise ValueError("Statbel workbook has no 2026 sheet")
    ws=wb[SHEET_NAME]
    header=None
    for n,row in enumerate(ws.iter_rows(min_col=1,max_col=12,values_only=True),start=1):
        if str(row[0]).strip().upper()=="NIS CODE":
            header=n
            actual=tuple(str(v).strip() for v in row[2:12])
            if actual!=HEADERS: raise ValueError(f"Unexpected household columns: {actual!r}")
            break
    if header is None: raise ValueError("NIS CODE header not found")
    municipal,provinces,regions={}, {}, {}
    belgium=None
    for row in ws.iter_rows(min_row=header+1,min_col=1,max_col=12,values_only=True):
        code=nis_code(row[0]); name=str(row[1]).strip() if row[1] is not None else ""
        if not code or not name: continue
        if code in by_id:
            if code in municipal: raise ValueError(f"Duplicate municipality NIS code: {code}")
            municipal[code]={"id":code,"name":by_id[code]["name"],**counts_from_row(row)}
        elif name=="België":
            if belgium is not None: raise ValueError("Duplicate Belgium aggregate")
            belgium=counts_from_row(row)
        elif name in REGIONS:
            key=REGIONS[name]
            if key in regions: raise ValueError(f"Duplicate regional aggregate: {key}")
            regions[key]=counts_from_row(row)
        elif name.startswith("Provincie "):
            key=name.removeprefix("Provincie ").strip()
            if key in provinces: raise ValueError(f"Duplicate provincial aggregate: {key}")
            provinces[key]=counts_from_row(row)
    missing=sorted(set(by_id)-set(municipal))
    if missing or len(municipal)!=565: raise ValueError(f"Municipality coverage {len(municipal)}/565; missing={missing}")
    if belgium is None: raise ValueError("Missing official Belgium aggregate")
    if set(regions)!=set(REGIONS.values()): raise ValueError(f"Regional coverage mismatch: {sorted(regions)}")
    province_names=sorted({m["province"] for m in municipalities if m["region"]!="Brussel"})
    if len(province_names)!=10 or set(provinces)!=set(province_names):
        raise ValueError(f"Provincial coverage mismatch: expected {province_names}; found {sorted(provinces)}")
    records=sorted(municipal.values(),key=lambda x:x["id"])
    assert_equal(sum_counts(records),belgium,"Belgium")
    province_records=[]
    for province in province_names:
        members=[r for r in records if by_id[r["id"]]["province"]==province]
        assert_equal(sum_counts(members),provinces[province],f"Province {province}")
        province_records.append({"name":province,**provinces[province]})
    region_records=[]
    for name,region in REGIONS.items():
        members=[r for r in records if by_id[r["id"]]["region"]==region]
        assert_equal(sum_counts(members),regions[region],f"Region {region}")
        region_records.append({"name":region,**regions[region]})
    output={"referenceDate":"2026-01-01","source":"Statbel","sourceUrl":SOURCE_URL,"geography":"565 huidige gemeenten (NIS/REFNIS 2025), 10 provincies, 3 gewesten en België","fields":list(FIELDS),"municipalities":records,"provinces":province_records,"regions":region_records,"belgium":belgium}
    target=Path(args.output); target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(output,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print(f"Imported {len(records)} municipalities, 10 provinces and 3 regions; all 10 fields reconcile to Belgium.")
    print(f"Output: {target} ({target.stat().st_size:,} bytes)")
    wb.close()

if __name__=="__main__": main()
