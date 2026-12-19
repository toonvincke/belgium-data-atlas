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
