#!/usr/bin/env python3
"""Probe the CC0 Infrabel main-track and operational-point GeoJSON exports."""
from __future__ import annotations

import json
import urllib.request
from collections import Counter
from pathlib import Path

OUT = Path("infrabel-inspection")
OUT.mkdir(exist_ok=True)
DATASETS = {
    "geosporen": "https://opendata.infrabel.be/api/explore/v2.1/catalog/datasets/geosporen/exports/geojson",
    "operationele-punten-van-het-netwerk": "https://opendata.infrabel.be/api/explore/v2.1/catalog/datasets/operationele-punten-van-het-netwerk/exports/geojson",
}

for dataset_id, url in DATASETS.items():
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
        print(f"\n{dataset_id}: HTTP {response.status}; {len(payload):,} bytes; {response.headers.get('Content-Type')}")
    if len(payload) < 1_000:
        raise SystemExit(f"{dataset_id} export is unexpectedly small")
    data = json.loads(payload)
    features = data.get("features", [])
    if not features:
        raise SystemExit(f"{dataset_id} export contains no GeoJSON features")
    geom_types = Counter((feature.get("geometry") or {}).get("type", "null") for feature in features)
    keys = sorted({key for feature in features for key in (feature.get("properties") or {}).keys()})
    print(f"Feature count: {len(features)}; geometry types: {dict(geom_types)}")
    print("Property keys:", keys)
    for feature in features[:3]:
        print("SAMPLE:", json.dumps(feature, ensure_ascii=False)[:1800])
    if dataset_id == "geosporen":
        props = [feature.get("properties", {}) for feature in features]
        for key in ["statut_exploitation", "operational_status", "status"]:
            if any(key in p for p in props):
                print(f"{key} counts:", dict(Counter(str(p.get(key)) for p in props)))
    else:
        props = [feature.get("properties", {}) for feature in features]
        for key in keys:
            values = Counter(str(p.get(key)) for p in props if p.get(key) not in (None, ""))
            if len(values) <= 30:
                print(f"{key} values:", dict(values.most_common(30)))
    (OUT / f"{dataset_id}.geojson").write_bytes(payload)

print("Infrabel source inspection complete.")
