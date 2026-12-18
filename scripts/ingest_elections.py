#!/usr/bin/env python3
"""Import official 2019/2024 Chamber results and harmonise to 565 current municipalities."""
from __future__ import annotations

import json
import re
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
OUTPUT_PATH = ROOT / "src/data/generated/elections-chamber-2019-2024.json"
REFNIS_URL = "https://statbel.fgov.be/sites/default/files/files/opendata/REFNIS%20code/TU_COM_REFNIS-20250101.xlsx"
REFNIS_PATH = ROOT / ".elections-import/TU_COM_REFNIS-20250101.xlsx"
ELECTION_DATES = {2019: date(2019, 5, 26), 2024: date(2024, 6, 9)}
XML_URL = "https://verkiezingsresultaten.belgium.be/xml/{year}_Chamber.xml"
SOURCE_PAGE = "https://verkiezingsresultaten.belgium.be/nl/open-data"

# Official Statbel crosswalk for the 2024/2025 municipal mergers.
# Unaffected municipalities retain their existing NIS code.
MERGER_TO_CURRENT = {
    "82003": "82039", "82005": "82039",  # Bastogne + Bertogne
    "11002": "11002", "11007": "11002",  # Antwerpen + Borsbeek
    "23023": "23106", "23024": "23106", "23032": "23106",  # Pajottegem
    "37012": "37021", "37018": "37021",  # Wingene + Ruiselede
    "37007": "37022", "37015": "37022",  # Tielt + Meulebeke
    "44012": "44086", "44048": "44086",  # Nazareth-De Pinte
    "44034": "44087", "44073": "44087",  # Lochristi + Wachtebeke
    "46014": "46029", "44045": "46029",  # Lokeren + Moerbeke
    "44040": "44088", "44043": "44088",  # Merelbeke-Melle
    "46003": "46030", "46013": "46030", "11056": "46030",  # Beveren-Kruibeke-Zwijndrecht
    "73006": "73110", "73032": "73110",  # Bilzen-Hoeselt
    "73009": "73111", "73083": "73111",  # Tongeren-Borgloon
    "71069": "71071", "71057": "71071",  # Tessenderlo-Ham
    "71022": "71072", "73040": "71072",  # Hasselt + Kortessem
}


def norm(value: Any) -> str:
    text = str(value).strip().lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def slug(value: str) -> str:
    return re.sub(r"\s+", "-", norm(value)).strip("-")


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


def download(url: str, target: Path) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"},
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        if response.status != 200:
            raise SystemExit(f"Download returned HTTP {response.status}: {url}")
        payload = response.read()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    return payload


def parse_int(value: Any) -> int:
    if value in (None, ""):
        return 0
    return int(str(value).strip().replace(".", "").replace(",", ""))


def build_aliases(refnis_path: Path) -> dict[int, dict[str, Any]]:
    workbook = load_workbook(refnis_path, read_only=True, data_only=True)
    sheet = workbook["TU_COM_REFNIS"]
    result: dict[int, dict[str, Any]] = {}

    for year, election_date in ELECTION_DATES.items():
        exact: dict[str, set[str]] = defaultdict(set)
        base: dict[str, set[str]] = defaultdict(set)
        valid_codes: set[str] = set()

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
                exact[norm(full)].add(code)
                if " (" in full:
                    base[norm(full.split(" (", 1)[0].strip())].add(code)

        exact_unique = {key: next(iter(codes)) for key, codes in exact.items() if len(codes) == 1}
        base_unique = {key: next(iter(codes)) for key, codes in base.items() if len(codes) == 1}
        # The election portal adds this qualifier; REFNIS stores the unqualified name.
        exact_unique[norm("Celles (lez-Tournai)")] = "57018"
        result[year] = {
            "exact": exact_unique,
            "base": base_unique,
            "validCodes": valid_codes,
        }
        print(f"{year}: {len(valid_codes)} REFNIS municipality codes valid on election day")

    workbook.close()
    return result


def map_municipality(node: ET.Element, aliases: dict[str, Any]) -> str:
    labels = [(label.attrib.get("language", ""), (label.text or "").strip()) for label in node.find("labels")]
    if any(value.endswith("(E5)") for _, value in labels):
        return "E5"
    matches = {
        aliases["exact"][norm(value)]
        for _, value in labels
        if norm(value) in aliases["exact"]
    }
    if len(matches) != 1:
        base_matches = {
            aliases["base"][norm(value)]
            for _, value in labels
            if norm(value) in aliases["base"]
        }
        if len(base_matches) == 1:
            matches = base_matches
    if len(matches) != 1:
        raise ValueError(f"Cannot uniquely map election municipality labels: {labels}")
    return next(iter(matches))


def parse_election(year: int, aliases: dict[str, Any], current_by_id: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    url = XML_URL.format(year=year)
    payload = download(url, ROOT / ".elections-import" / f"{year}_Chamber.xml")
    root = ET.fromstring(payload)
    nodes = [node for node in root if node.attrib.get("description") == "Municipality"]

    aggregates: dict[str, dict[str, Any]] = {}
    seen_old_codes: set[str] = set()
    e5_count = 0
    blank_vote_unavailable = 0
    declared_vote_mismatches = 0

    for node in nodes:
        old_code = map_municipality(node, aliases)
        if old_code == "E5":
            e5_count += 1
            continue
        if old_code in seen_old_codes:
            raise SystemExit(f"Duplicate municipality result for NIS {old_code} in {year}")
        seen_old_codes.add(old_code)

        current_code = MERGER_TO_CURRENT.get(old_code, old_code)
        if current_code not in current_by_id:
            raise SystemExit(f"Election NIS {old_code} maps to unknown current NIS {current_code}")

        list_votes: dict[str, int] = Counter()
        list_labels: dict[str, Counter[str]] = defaultdict(Counter)
        list_nodes = [item for group in node.findall("lists") for item in group.findall("list")]
        for item in list_nodes:
            label = str(item.attrib.get("party", "")).strip()
            votes = parse_int(item.attrib.get("votes"))
            if not label or votes < 0:
                raise SystemExit(f"Invalid list result in {year}, NIS {old_code}: {item.attrib}")
            list_id = slug(label)
            if not list_id:
                raise SystemExit(f"Party/list label normalizes to empty value: {label!r}")
            list_votes[list_id] += votes
            list_labels[list_id][label] += 1

        valid_votes = sum(list_votes.values())
        if valid_votes <= 0:
            raise SystemExit(f"No valid list votes in {year}, NIS {old_code}")

        declared_valid = parse_int(node.attrib.get("valid-votes"))
        blank_value = parse_int(node.attrib.get("blank-votes"))
        if declared_valid != valid_votes:
            # Six facility municipalities contain both language electoral colleges;
            # the XML's declared total/blank count only covers one group.
            declared_vote_mismatches += 1
            blank_votes: int | None = None
            blank_vote_unavailable += 1
        else:
            blank_votes = blank_value

        current = aggregates.setdefault(current_code, {
            "validVotes": 0,
            "blankVotes": 0,
            "blankVotesComplete": True,
            "lists": Counter(),
            "labels": defaultdict(Counter),
            "sourceMunicipalityCount": 0,
            "sourceNisCodes": [],
        })
        current["validVotes"] += valid_votes
        current["sourceMunicipalityCount"] += 1
        current["sourceNisCodes"].append(old_code)
        if blank_votes is None:
            current["blankVotesComplete"] = False
        else:
            current["blankVotes"] += blank_votes
        for list_id, votes in list_votes.items():
            current["lists"][list_id] += votes
            current["labels"][list_id].update(list_labels[list_id])

    missing_old = sorted(aliases["validCodes"] - seen_old_codes)
    if missing_old or len(seen_old_codes) != 581:
        raise SystemExit(f"{year}: expected 581 source municipalities; mapped {len(seen_old_codes)}; missing {missing_old[:20]}")

    if year == 2024 and e5_count != 11:
        raise SystemExit(f"2024: expected 11 E5 special voting centres, found {e5_count}")
    if year == 2019 and e5_count != 0:
        raise SystemExit(f"2019: expected no E5 special centres, found {e5_count}")
    if declared_vote_mismatches != 6:
        raise SystemExit(f"{year}: expected 6 dual-language municipality vote-total exceptions, found {declared_vote_mismatches}")
    if len(aggregates) != 565 or set(aggregates) != set(current_by_id):
        missing_current = sorted(set(current_by_id) - set(aggregates))
        extra_current = sorted(set(aggregates) - set(current_by_id))
        raise SystemExit(f"{year}: current municipality coverage failed; missing={missing_current[:10]}, extra={extra_current[:10]}")

    output: dict[str, Any] = {}
    for current_code, aggregate in aggregates.items():
        valid_votes = aggregate["validVotes"]
        lists = []
        for list_id, votes in aggregate["lists"].items():
            label = aggregate["labels"][list_id].most_common(1)[0][0]
            lists.append({
                "id": list_id,
                "name": label,
                "votes": int(votes),
                "share": round(votes / valid_votes * 100, 1),
            })
        lists.sort(key=lambda item: (-item["votes"], item["name"].casefold()))
        if not lists or lists[0]["votes"] <= 0:
            raise SystemExit(f"{year}: missing leading list for current NIS {current_code}")
        blank_votes = int(aggregate["blankVotes"]) if aggregate["blankVotesComplete"] else None
        blank_share = (
            round(blank_votes / (valid_votes + blank_votes) * 100, 1)
            if blank_votes is not None and valid_votes + blank_votes > 0
            else None
        )
        output[current_code] = {
            "validVotes": int(valid_votes),
            "blankVotes": blank_votes,
            "blankShare": blank_share,
            "lists": lists,
            "leadingListId": lists[0]["id"],
            "leadingListShare": lists[0]["share"],
            "sourceMunicipalityCount": aggregate["sourceMunicipalityCount"],
        }

        if sum(item["votes"] for item in lists) != valid_votes:
            raise SystemExit(f"{year}: party vote totals do not reconcile for NIS {current_code}")
        if abs(sum(item["share"] for item in lists) - 100) > max(0.2, len(lists) * 0.051):
            raise SystemExit(f"{year}: rounded party shares do not reconcile for NIS {current_code}")

    print(
        f"{year}: 581 source municipalities → 565 current municipalities; "
        f"E5 excluded={e5_count}; blank-vote totals unavailable={blank_vote_unavailable}"
    )
    return output, {
        "year": year,
        "electionDate": ELECTION_DATES[year].isoformat(),
        "sourceFile": url,
        "sourceMunicipalityCount": len(seen_old_codes),
        "currentMunicipalityCount": len(output),
        "e5SpecialCentresExcluded": e5_count,
        "municipalitiesWithIncompleteBlankVotes": blank_vote_unavailable,
        "validVotes": sum(item["validVotes"] for item in output.values()),
    }


def main() -> None:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    current_by_id = {str(item["id"]).zfill(5): item for item in municipalities}
    if len(current_by_id) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(current_by_id)}")

    refnis_bytes = download(REFNIS_URL, REFNIS_PATH)
    aliases = build_aliases(REFNIS_PATH)
    current_codes = set(current_by_id)
    for year in ELECTION_DATES:
        mapped_codes = {
            MERGER_TO_CURRENT.get(code, code)
            for code in aliases[year]["validCodes"]
        }
        if mapped_codes != current_codes:
            raise SystemExit(f"{year}: Statbel REFNIS + official merger crosswalk does not yield current 565 codes")

    results_by_year: dict[int, dict[str, Any]] = {}
    election_metadata = []
    for year in ELECTION_DATES:
        results, metadata = parse_election(year, aliases[year], current_by_id)
        results_by_year[year] = results
        election_metadata.append(metadata)

    rows = []
    for code, municipality in sorted(current_by_id.items()):
        rows.append({
            "id": code,
            "name": municipality["name"],
            "elections": {
                str(year): results_by_year[year][code]
                for year in ELECTION_DATES
            },
        })

    result = {
        "metadata": {
            "datasetId": "federal-chamber-elections-2019-2024",
            "title": "Federale Kamerverkiezingen 2019 en 2024 per huidige gemeente",
            "publisher": "FOD Binnenlandse Zaken / IBZ",
            "sourcePage": SOURCE_PAGE,
            "license": "IBZ has waived all copyright or related rights to the official election results, to the extent permitted by law (public-domain dedication).",
            "attribution": "Official election results: FOD Binnenlandse Zaken / IBZ.",
            "refnisFile": REFNIS_URL,
            "refnisDownloadBytes": len(refnis_bytes),
            "elections": election_metadata,
            "geography": "The 581 municipalities in each election XML are harmonised to the current 565 municipality NIS codes using the official Statbel REFNIS nomenclature and the Statbel municipal-merger crosswalk.",
            "method": "Party/list votes are summed across source municipalities that merged into a current municipality. Party vote shares use the sum of all list votes as denominator. The 2024 XML's 11 E5 special voting centres are excluded.",
            "caveats": "No registered-voter denominator is published in these municipality XML exports, so no turnout rate is calculated. In six facility municipalities the XML includes votes for both language electoral colleges but the declared valid/blank totals cover only one; list votes are combined, while blank-vote totals are left null for affected current municipalities.",
            "retrievedAt": datetime.now(timezone.utc).isoformat(),
            "recordCount": len(rows),
            "electionYears": list(ELECTION_DATES),
        },
        "municipalities": rows,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(f"REFNIS workbook: {len(refnis_bytes):,} bytes")
    print(f"Validated {len(rows)} current municipalities for both elections.")
    print(f"Output: {OUTPUT_PATH.relative_to(ROOT)} ({OUTPUT_PATH.stat().st_size:,} bytes)")
    for file in ROOT.joinpath(".elections-import").glob("*"):
        file.unlink(missing_ok=True)
    ROOT.joinpath(".elections-import").rmdir()


if __name__ == "__main__":
    main()
