#!/usr/bin/env python3
"""Check all annual Statbel VAT archives and resolve the current NACE-2025 release URLs."""
from __future__ import annotations
import concurrent.futures, json, urllib.request, urllib.error
from html.parser import HTMLParser
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE="https://statbel.fgov.be/sites/default/files/files/opendata/btw-plichtige/rechtsvorm/"
URLS=[]
for year in range(2008,2025):
 URLS.extend([
  BASE+f"TF_VAT_NACE_MDB_{year}.zip",
  BASE+f"TF_VAT_NACE_{year}.zip",
 ])
for name in [
 "TF_VAT_NACE_MDB_2025.zip",
 "TF_VAT_NACE_MDB_2025_NACE2008.zip",
 "TF_VAT_NACE_MDB_2025_NACE2025.zip",
 "TF_VAT_NACE_MDB_2025_NACEBEL2008.zip",
 "TF_VAT_NACE_MDB_2025_NACEBEL2025.zip",
 "TF_VAT_NACE_MDB_2025_NACEBEL_2008.zip",
 "TF_VAT_NACE_MDB_2025_NACEBEL_2025.zip",
 "TF_VAT_NACE_2025.zip",
 "TF_VAT_NACE_2025_NACE2008.zip",
 "TF_VAT_NACE_2025_NACE2025.zip",
 "TF_VAT_NACE_2025_NACEBEL2008.zip",
 "TF_VAT_NACE_2025_NACEBEL2025.zip",
 "TF_VAT_NACE_2025_NACEBEL_2008.zip",
 "TF_VAT_NACE_2025_NACEBEL_2025.zip",
 "TF_VAT_NACE_2025_2008.zip",
 "TF_VAT_NACE_2025_2025.zip",
]:
 URLS.append(BASE+name)

def probe(url):
 item={"url":url}
 try:
  req=urllib.request.Request(url,headers={"User-Agent":"BelgiumDataAtlas/1.0"},method="HEAD")
  with urllib.request.urlopen(req,timeout=12) as response:
   item.update(status=response.status,contentLength=response.headers.get("Content-Length"),contentType=response.headers.get("Content-Type"))
 except urllib.error.HTTPError as error: item["status"]=error.code
 except Exception as error: item["error"]=repr(error)
 return item

with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
 results=list(pool.map(probe,URLS))

dcat_url="https://doc.statbel.be/publications/DCAT/DCAT_opendata_datasets.ttl"
request=urllib.request.Request(dcat_url,headers={"User-Agent":"BelgiumDataAtlas/1.0"})
with urllib.request.urlopen(request,timeout=90) as response:
 dcat=response.read().decode("utf-8",errors="replace")
lines=dcat.splitlines()
matches=[]
for i,line in enumerate(lines):
 if any(term in line.lower() for term in ("9994043","annual evolution of vat-registered enterprises","tf_vat_nace")):
  matches.append({"line":i+1,"context":lines[max(0,i-8):min(len(lines),i+25)]})
special_file_url=BASE+"TF_VAT_NACE_2019.zip"
special_req=urllib.request.Request(special_file_url,headers={"User-Agent":"BelgiumDataAtlas/1.0"})
with urllib.request.urlopen(special_req,timeout=90) as response:
 special_payload=response.read()
import io, zipfile
with zipfile.ZipFile(io.BytesIO(special_payload)) as archive:
 special_files=[{"name":n,"bytes":archive.getinfo(n).file_size} for n in archive.namelist()]


class Anchors(HTMLParser):
 def __init__(self):
  super().__init__()
  self.items=[]
  self.current=None
 def handle_starttag(self,tag,attrs):
  if tag.lower()=="a":
   href=dict(attrs).get("href")
   if href: self.current={"href":href,"text":""}
 def handle_data(self,data):
  if self.current is not None: self.current["text"]+=data.strip()+" "
 def handle_endtag(self,tag):
  if tag.lower()=="a" and self.current is not None:
   self.items.append(self.current)
   self.current=None

page_results=[]
for page_url in [
 "https://statbel.fgov.be/en/open-data/enterprises-subject-vat-according-legal-form-15",
 "https://statbel.fgov.be/fr/open-data/entreprises-assujetties-la-tva-par-forme-juridique-15",
]:
 item={"url":page_url}
 try:
  req=urllib.request.Request(page_url,headers={"User-Agent":"Mozilla/5.0 (compatible; BelgiumDataAtlas/1.0)"})
  with urllib.request.urlopen(req,timeout=45) as response:
   html=response.read().decode("utf-8",errors="replace")
   item["status"]=response.status
   item["bytes"]=len(html.encode("utf-8"))
  parser=Anchors(); parser.feed(html)
  item["anchors"]=[a for a in parser.items if any(term in (a["href"]+" "+a["text"]).lower() for term in ("vat","nace","mdb","2025","sqlite"))]
 except Exception as error:
  item["error"]=repr(error)
 page_results.append(item)

report={
 "pageResults":page_results,
 "2019Archive":{"url":special_file_url,"bytes":len(special_payload),"files":special_files},
 "archiveChecks":results,
 "availableArchives":[x for x in results if x.get("status")==200],
 "dcatUrl":dcat_url,
 "dcatBytes":len(dcat.encode("utf-8")),
 "dcatMatches":matches[:100],
}
(ROOT/"statbel-active-vat-catalogue-probe.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("Available archives:",len(report["availableArchives"]))
print(json.dumps(report["availableArchives"],ensure_ascii=False))
print("DCAT matches:",len(matches))
