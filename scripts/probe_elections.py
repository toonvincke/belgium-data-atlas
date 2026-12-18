#!/usr/bin/env python3
"""Inspect official federal Chamber election XML exports (2019 and 2024)."""
from __future__ import annotations

import json
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

OUT = Path("elections-inspection")
OUT.mkdir(exist_ok=True)
YEARS = (2019, 2024)
preview = {"files": []}

for year in YEARS:
    url = f"https://verkiezingsresultaten.belgium.be/xml/{year}_Chamber.xml"
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
    with urllib.request.urlopen(request, timeout=180) as response:
        payload = response.read()
        print(f"\n{year}: HTTP {response.status}; {len(payload):,} bytes; {response.headers.get('Content-Type')}")
    if len(payload) < 10_000:
        raise SystemExit(f"{year} XML export is unexpectedly small")
    target = OUT / f"{year}_Chamber.xml"
    target.write_bytes(payload)
    root = ET.fromstring(payload)
    tag_counts = Counter(element.tag.split("}")[-1] for element in root.iter())
    attr_keys = Counter(key for element in root.iter() for key in element.attrib)
    print("Root:", root.tag, root.attrib)
    print("Most common tags:", tag_counts.most_common(30))
    print("Attribute keys:", attr_keys.most_common(40))

    examples = []
    for element in root.iter():
        attrs = {key: value for key, value in element.attrib.items()}
        text = (element.text or "").strip()
        combined = " ".join([element.tag, *attrs.keys(), *attrs.values(), text]).lower()
        if any(term in combined for term in ("gemeente", "municipality", "commune", "nis", "codecommune", "communeid")):
            if attrs or text:
                examples.append({"tag": element.tag.split("}")[-1], "attributes": attrs, "text": text[:200]})
            if len(examples) >= 30:
                break
    print("Municipality/code-like examples:")
    for item in examples[:15]:
        print(item)

    preview["files"].append({
        "year": year,
        "url": url,
        "bytes": len(payload),
        "root": root.tag,
        "rootAttributes": root.attrib,
        "tagCounts": dict(tag_counts),
        "attributeKeys": dict(attr_keys),
        "examples": examples,
    })

(OUT / "preview.json").write_text(json.dumps(preview, ensure_ascii=False, indent=2), encoding="utf-8")
print("Election XML inspection complete.")
