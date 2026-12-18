#!/usr/bin/env python3
"""Inspect official IBZ 2024 European and regional election XML exports."""
from __future__ import annotations

import json
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "election-xml-probe" / "preview.json"
BASE = "https://verkiezingsresultaten.belgium.be/xml/"
FILES = {
    "european": "2024_ParlementEurope.xml",
    "flanders": "2024_ParlementFlanders.xml",
    "wallonia": "2024_ParlementWallonia.xml",
    "brussels": "2024_ParlementBrussels.xml",
    "germanCommunity": "2024_ParlementGermanRegion.xml",
}


def parse_int(value: str | None) -> int:
    if not value:
        return 0
    return int(value.strip().replace(".", "").replace(",", ""))


def download(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"},
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        if response.status != 200:
            raise SystemExit(f"IBZ download returned HTTP {response.status}: {url}")
        payload = response.read()
    return payload


def inspect(name: str, filename: str) -> dict:
    url = BASE + filename
    payload = download(url)
    root = ET.fromstring(payload)
    nodes = [node for node in root if node.attrib.get("description") == "Municipality"]
    special = 0
    list_count = 0
    group_count = 0
    mismatch_count = 0
    zero_vote_count = 0
    languages: Counter[str] = Counter()
    sample = []
    for node in nodes:
        labels_node = node.find("labels")
        labels = [
            {"language": label.attrib.get("language", ""), "text": (label.text or "").strip()}
            for label in (list(labels_node) if labels_node is not None else [])
        ]
        if any(item["text"].endswith("(E5)") for item in labels):
            special += 1
        for item in labels:
            languages[item["language"]] += 1
        groups = node.findall("lists")
        group_count += len(groups)
        lists = [item for group in groups for item in group.findall("list")]
        list_count += len(lists)
        votes = sum(parse_int(item.attrib.get("votes")) for item in lists)
        declared = parse_int(node.attrib.get("valid-votes"))
        if votes <= 0:
            zero_vote_count += 1
        if declared != votes:
            mismatch_count += 1
        if len(sample) < 3:
            sample.append({
                "attributes": node.attrib,
                "labels": labels,
                "listGroupCount": len(groups),
                "lists": [item.attrib for item in lists[:8]],
            })
    return {
        "name": name,
        "file": filename,
        "url": url,
        "bytes": len(payload),
        "rootTag": root.tag,
        "rootAttributes": root.attrib,
        "directMunicipalityNodes": len(nodes),
        "specialE5Nodes": special,
        "listGroups": group_count,
        "listRecords": list_count,
        "declaredValidVoteMismatches": mismatch_count,
        "municipalitiesWithoutListVotes": zero_vote_count,
        "labelLanguages": dict(languages),
        "sampleMunicipalities": sample,
    }


def main() -> None:
    results = [inspect(name, filename) for name, filename in FILES.items()]
    output = {
        "publisher": "FOD Binnenlandse Zaken / IBZ",
        "sourcePage": "https://verkiezingsresultaten.belgium.be/nl/XmlOverview/Index",
        "retrievedAt": datetime.now(timezone.utc).isoformat(),
        "results": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for result in results:
        print(
            f"{result['name']}: {result['directMunicipalityNodes']} municipality nodes; "
            f"{result['specialE5Nodes']} E5; {result['listRecords']} list records; "
            f"{result['declaredValidVoteMismatches']} declared-total mismatches"
        )
    print(f"Preview: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
