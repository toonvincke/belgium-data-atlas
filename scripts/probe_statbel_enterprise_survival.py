#!/usr/bin/env python3
"""Inspect Statbel's annual VAT-enterprise survival open-data file."""
from __future__ import annotations

import io
import json
import urllib.request
import zipfile

URL = "https://statbel.fgov.be/sites/default/files/files/opendata/TF_VAT_SURVIVAL/TF_VAT_SURVIVALS.zip"


def main():
    request = urllib.request.Request(URL, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
        headers = dict(response.headers.items())
    report = {"url": URL, "downloadBytes": len(payload), "headers": headers, "files": []}
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        for name in archive.namelist():
            raw = archive.read(name)
            item = {"name": name, "bytes": len(raw)}
            if name.lower().endswith((".txt", ".csv", ".tsv")):
                text = raw.decode("utf-8-sig", errors="replace")
                lines = text.splitlines()
                item["lineCount"] = len(lines)
                item["firstLines"] = lines[:35]
            report["files"].append(item)
    with open("statbel-enterprise-survival-probe.json", "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
