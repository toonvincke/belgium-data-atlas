#!/usr/bin/env python3
"""Validate municipality-name mapping for 2019/2024 Chamber election XML."""
from __future__ import annotations

import re
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
REFNIS_URL = "https://statbel.fgov.be/sites/default/files/files/opendata/REFNIS%20code/TU_COM_REFNIS-20250101.xlsx"
REFNIS_PATH = Path("/tmp/TU_COM_REFNIS-20250101.xlsx")
ELECTION_DATES = {2019: date(2019, 5, 26), 2024: date(2024, 6, 9)}
XML_URL = "https://verkiezingsresultaten.belgium.be/xml/{year}_Chamber.xml"
MERGER_TO_CURRENT = {
    "82003": "82039", "82005": "82039",
    "11002": "11002", "11007": "11002",
    "23023": "23106", "23024": "23106", "23032": "23106",
    "37012": "37021", "37018": "37021",
    "37007": "37022", "37015": "37022",
    "44012": "44086", "44048": "44086",
    "44034": "44087", "44073": "44087",
    "46014": "46029", "44045": "46029",
    "44040": "44088", "44043": "44088",
    "46003": "46030", "46013": "46030", "11056": "46030",
    "73006": "73110", "73032": "73110",
    "73009": "73111", "73083": "73111",
    "71069": "71071", "71057": "71071",
    "71022": "71072", "73040": "71072",
}


def norm(value: Any) -> str:
    text = str(value).strip().lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def as_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Unknown REFNIS date value: {value!r}")


request = urllib.request.Request(REFNIS_URL, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
with urllib.request.urlopen(request, timeout=90) as response:
    REFNIS_PATH.write_bytes(response.read())

wb = load_workbook(REFNIS_PATH, read_only=True, data_only=True)
sheet = wb["TU_COM_REFNIS"]
aliases_by_year = {}
for year, election_date in ELECTION_DATES.items():
    exact: dict[str, set[str]] = {}
    base: dict[str, set[str]] = {}
    valid_codes = set()
    for row in sheet.iter_rows(min_row=2, values_only=True):
        level, code, _parent, german, french, dutch, start, end = row[:8]
        if str(level) != "4" or not code:
            continue
        if not (as_date(start) <= election_date <= as_date(end)):
            continue
        code = str(code).zfill(5)
        valid_codes.add(code)
        for label in (german, french, dutch):
            if not label:
                continue
            full = str(label).strip()
            exact.setdefault(norm(full), set()).add(code)
            if " (" in full:
                base_name = full.split(" (", 1)[0].strip()
                base.setdefault(norm(base_name), set()).add(code)
    aliases_by_year[year] = {
        "exact": {k: next(iter(v)) for k, v in exact.items() if len(v) == 1},
        "base": {k: next(iter(v)) for k, v in base.items() if len(v) == 1},
        "ambiguous": {k for k, v in exact.items() if len(v) > 1},
        "valid_codes": valid_codes,
    }
    # The portal uses a disambiguating suffix not present in the REFNIS label.
    aliases_by_year[year]["exact"][norm("Celles (lez-Tournai)")] = "57018"
    print(f"{year} REFNIS municipality codes valid on election day: {len(valid_codes)}")

for year, election_date in ELECTION_DATES.items():
    url = XML_URL.format(year=year)
    request = urllib.request.Request(url, headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"})
    with urllib.request.urlopen(request, timeout=180) as response:
        payload = response.read()
    root = ET.fromstring(payload)
    nodes = [node for node in root if node.attrib.get("description") == "Municipality"]
    excluded_e5 = 0
    mapped = {}
    unknown = []
    duplicates = []
    list_group_counts = Counter()
    list_vote_mismatches = []
    for node in nodes:
        labels = [(label.attrib.get("language", ""), (label.text or "").strip()) for label in node.find("labels")]
        if any(value.endswith("(E5)") for _, value in labels):
            excluded_e5 += 1
            continue
        aliases = aliases_by_year[year]
        matches = {aliases["exact"][norm(value)] for _, value in labels if norm(value) in aliases["exact"]}
        if len(matches) != 1:
            base_matches = {aliases["base"][norm(value)] for _, value in labels if norm(value) in aliases["base"]}
            matches = base_matches if len(base_matches) == 1 else matches
        if len(matches) != 1:
            unknown.append(labels)
            continue
        old_code = next(iter(matches))
        if old_code in mapped:
            duplicates.append((old_code, labels, mapped[old_code]))
            continue
        current_code = MERGER_TO_CURRENT.get(old_code, old_code)
        mapped[old_code] = current_code

        groups = node.findall("lists")
        list_group_counts[len(groups)] += 1
        all_list_votes = sum(int(item.attrib.get("votes", "0")) for group in groups for item in group.findall("list"))
        if len(groups) == 1:
            declared_valid = int(node.attrib.get("valid-votes", "0") or 0)
            if all_list_votes != declared_valid:
                list_vote_mismatches.append((old_code, labels, declared_valid, all_list_votes))

    expected_codes = aliases_by_year[year]["valid_codes"]
    missing = sorted(expected_codes - set(mapped))
    current_codes = set(MERGER_TO_CURRENT.get(code, code) for code in expected_codes)
    print(f"\n{year}: XML municipality nodes={len(nodes)}, E5 excluded={excluded_e5}, mapped={len(mapped)}, missing={len(missing)}, unknown={len(unknown)}, duplicates={len(duplicates)}")
    print(f"{year}: unique current municipalities after merger crosswalk={len(current_codes)}")
    print(f"{year}: lists groups per municipality={dict(list_group_counts)}; single-group vote mismatches={len(list_vote_mismatches)}")
    if missing:
        print("MISSING CODES:", missing[:20])
    if unknown:
        print("UNKNOWN LABELS:", unknown[:20])
    if duplicates:
        print("DUPLICATE MAPPINGS:", duplicates[:10])
    if list_vote_mismatches:
        print("LIST VOTE MISMATCHES:", list_vote_mismatches[:10])
    if len(mapped) != len(expected_codes) or missing or unknown or duplicates or len(current_codes) != 565:
        raise SystemExit(f"{year} municipality mapping failed validation")

wb.close()
print("\nElection municipality crosswalk validated.")
