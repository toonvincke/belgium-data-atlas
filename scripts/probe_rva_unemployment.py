#!/usr/bin/env python3
"""Download and inspect the RVA's official municipal full-unemployment workbook."""
from __future__ import annotations

import json
import re
import unicodedata
import urllib.request
from pathlib import Path

import xlrd
from openpyxl import load_workbook

URL = "https://www.rva.be/sites/default/files/assets/statistiques/113/CCI_Commune_Statut_UP_NL.xls"
REFNIS_URL = "https://statbel.fgov.be/sites/default/files/files/opendata/REFNIS%20code/TU_COM_REFNIS-20250101.xlsx"
OUT = Path("rva-unemployment")
OUT.mkdir(exist_ok=True)
target = OUT / "CCI_Commune_Statut_UP_NL.xls"

request = urllib.request.Request(URL, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
with urllib.request.urlopen(request, timeout=90) as response:
    payload = response.read()
    print(f"RVA download: HTTP {response.status}; {len(payload):,} bytes; {response.headers.get('Content-Type')}")

if len(payload) < 10_000:
    raise SystemExit(f"Downloaded RVA workbook is unexpectedly small: {len(payload)} bytes")
target.write_bytes(payload)

book = xlrd.open_workbook(target, on_demand=True)
municipalities = json.loads(Path("src/data/generated/municipalities.json").read_text(encoding="utf-8"))
current_names = {str(m["name"]).strip() for m in municipalities}
preview = {"sourceUrl": URL, "bytes": len(payload), "sheets": []}
for sheet in book.sheets():
    rows = []
    for row_index in range(min(sheet.nrows, 28)):
        values = [sheet.cell_value(row_index, col) for col in range(min(sheet.ncols, 16))]
        rows.append(values)
    names = {str(sheet.cell_value(row_index, 0)).strip() for row_index in range(6, sheet.nrows) if sheet.cell_value(row_index, 0)}
    matched = names & current_names
    missing = sorted(current_names - names)
    extra = sorted(names - current_names)
    print(f"Municipality-name match: {len(matched)}/565; missing current names: {missing[:20]}; extra names: {extra[:20]}")
    for key in ["Pajottegem", "Galmaarden", "Gooik", "Herne", "Beveren-Kruibeke-Zwijndrecht", "Beveren", "Kruibeke", "Zwijndrecht", "Tessenderlo-Ham", "Tessenderlo", "Ham"]:
        if key in names:
            print(f"MERGER NAME PRESENT: {key}")
    preview["sheets"].append({
        "name": sheet.name,
        "rows": sheet.nrows,
        "columns": sheet.ncols,
        "preview": rows, "municipalityNameMatches": len(matched), "missingNames": missing, "extraNames": extra,
    })
    print(f"\nSHEET {sheet.name}: {sheet.nrows} rows x {sheet.ncols} columns")
    for row in rows[:20]:
        print(row)

(OUT / "preview.json").write_text(json.dumps(preview, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
book.release_resources()

ref_request = urllib.request.Request(REFNIS_URL, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
with urllib.request.urlopen(ref_request, timeout=60) as response:
    ref_payload = response.read()
    print(f"REFNIS download: HTTP {response.status}; {len(ref_payload):,} bytes")
ref_path = OUT / "TU_COM_REFNIS-20250101.xlsx"
ref_path.write_bytes(ref_payload)
ref_wb = load_workbook(ref_path, read_only=True, data_only=True)
ref_preview = {"sourceUrl": REFNIS_URL, "sheets": []}
for ref_sheet in ref_wb.worksheets:
    sample = []
    for row in ref_sheet.iter_rows(min_row=1, max_row=min(ref_sheet.max_row or 1, 16), values_only=True):
        sample.append([str(value) if value is not None else None for value in row[:16]])
    ref_preview["sheets"].append({"name": ref_sheet.title, "rows": ref_sheet.max_row, "columns": ref_sheet.max_column, "preview": sample})
    print(f"REFNIS SHEET {ref_sheet.title}: {ref_sheet.max_row} rows x {ref_sheet.max_column} columns")
    for row in sample[:12]:
        print(row)
ref_wb.close()
(OUT / "refnis-preview.json").write_text(json.dumps(ref_preview, ensure_ascii=False, indent=2), encoding="utf-8")

def norm_name(value):
    text = str(value).strip().lower()
    text = text.replace("ü", "ue").replace("ö", "oe").replace("ä", "ae").replace("ß", "ss")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", text).strip()

ref_wb = load_workbook(ref_path, read_only=True, data_only=True)
ref_sheet = ref_wb["TU_COM_REFNIS"]
aliases = {}
collisions = []
for row in ref_sheet.iter_rows(min_row=2, values_only=True):
    level, code, _parent, german, french, dutch, _start, end = row[:8]
    if str(level) != "4" or str(code).zfill(5) not in {str(m["id"]).zfill(5) for m in municipalities}:
        continue
    end_text = str(end)
    if "9999" not in end_text:
        continue
    code = str(code).zfill(5)
    for name in (german, french, dutch):
        if not name:
            continue
        key = norm_name(name)
        if key in aliases and aliases[key] != code:
            collisions.append((name, aliases[key], code))
        else:
            aliases[key] = code

print(f"Current municipality REFNIS aliases: {len(aliases)}; collisions: {collisions[:10]}")
current_codes = {str(m["id"]).zfill(5) for m in municipalities}
for sheet in book.sheets():
    mapped = set()
    unknown = []
    for row_index in range(6, sheet.nrows):
        name = str(sheet.cell_value(row_index, 0)).strip()
        if not name:
            continue
        code = aliases.get(norm_name(name))
        if code:
            mapped.add(code)
        else:
            unknown.append(name)
    missing = sorted(current_codes - mapped)
    print(f"{sheet.name}: {len(mapped)}/565 municipality names mapped; missing codes: {missing[:15]}; unmatched labels: {unknown[:15]}")

ref_wb.close()
print("Inspection complete.")
