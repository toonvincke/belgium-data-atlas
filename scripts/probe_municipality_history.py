#!/usr/bin/env python3
"""Check historical municipality boundary exports for election-result harmonisation."""
from __future__ import annotations

import json
import urllib.request

BASE = "https://public.opendatasoft.com/api/explore/v2.1/catalog/datasets/georef-belgium-municipality"
for suffix in ("", "/records?limit=1"):
    url = BASE + suffix
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = response.read()
        print(f"METADATA {url}: HTTP {response.status}; {len(payload):,} bytes")
    data = json.loads(payload)
    if "fields" in data:
        print("FIELDS:", [field.get("name") for field in data["fields"]])
    if "results" in data and data["results"]:
        print("RECORD SAMPLE PROPERTIES:", {k: v for k, v in data["results"][0].items() if k != "geo_shape"})

for year in (2019, 2024, 2025):
    url = BASE + f"/exports/geojson?where=year%3D%27{year}%27"
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
        print(f"YEAR {year}: HTTP {response.status}; {len(payload):,} bytes; {response.headers.get('Content-Type')}")
    data = json.loads(payload)
    features = data.get("features", [])
    print(f"YEAR {year} features: {len(features)}")
    if features:
        print("SAMPLE PROPERTIES:", data["features"][0].get("properties", {}))
