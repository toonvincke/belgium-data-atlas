#!/usr/bin/env python3
"""Temporary CI probe: print Statbel fiscal-income aggregate rows and their definitions."""
import json, urllib.request
from pathlib import Path
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
URL="https://statbel.fgov.be/sites/default/files/files/documents/Huishoudens/10.9%20Fiscale%20inkomens/fisc2024_C_NL.xlsx"
municipalities=json.loads((ROOT/"src/data/generated/municipalities.json").read_text())
ids={str(m["id"]).zfill(5) for m in municipalities}
req=urllib.request.Request(URL,headers={"User-Agent":"BelgiumInsight-income-probe/1.0"})
with urllib.request.urlopen(req,timeout=90) as r: payload=r.read()
import io
wb=load_workbook(io.BytesIO(payload),read_only=True,data_only=True)
ws=wb["Totaal"]
header=None
for i,row in enumerate(ws.iter_rows(values_only=True),start=1):
    vals=[str(v).strip() if v is not None else "" for v in row]
    if "NIS code" in vals and "Welvaartsindex" in vals:
        header=i; headers=vals; break
if header is None: raise SystemExit("header not found")
cols={k:headers.index(k) for k in ["Administratieve Eenheid","NIS code","Aantal aangiften met nul netto belastbaar inkomen","Totaal","Aantal inwoners","Totaal netto belastbaar inkomen","Gemiddeld inkomen per aangifte","Mediaan inkomen per aangifte","Gemiddeld inkomen per inwoner","Welvaartsindex"]}
def num(row,key):
    v=row[cols[key]] if len(row)>cols[key] else None
    return v if isinstance(v,(int,float)) else str(v) if v is not None else None
for row in ws.iter_rows(min_row=header+1,values_only=True):
    code=str(row[cols["NIS code"]]).strip() if row[cols["NIS code"]] is not None else ""
    if code.endswith(".0"): code=code[:-2]
    code=code.zfill(5) if code.isdigit() else code
    name=str(row[cols["Administratieve Eenheid"]]).strip() if row[cols["Administratieve Eenheid"]] is not None else ""
    if code and code not in ids and any(k in name.lower() for k in ["gewest","provincie","belgië","duits","communauté"]):
        print(json.dumps({"name":name,"code":code,**{k:num(row,k) for k in list(cols)[2:]}},ensure_ascii=False))
wb.close()
