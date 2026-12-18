#!/usr/bin/env python3
"""Import official 2024 European and regional parliament results per current municipality."""
from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ingest_elections as base  # Reuse the validated Statbel REFNIS crosswalk and label mapping.

MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
OUTPUT_PATH = ROOT / "src/data/generated/elections-2024-european-regional.json"
PREVIEW_PATH = ROOT / "election-xml-probe/preview.json"
XML_BASE = "https://verkiezingsresultaten.belgium.be/xml/"
FILES = {
    "european": "2024_ParlementEurope.xml",
    "flanders": "2024_ParlementFlanders.xml",
    "wallonia": "2024_ParlementWallonia.xml",
    "brussels": "2024_ParlementBrussels.xml",
    "germanCommunity": "2024_ParlementGermanRegion.xml",
}
PARLIAMENT_NAMES = {
    "flanders": "Vlaams Parlement",
    "wallonia": "Waals Parlement",
    "brussels": "Brussels Hoofdstedelijk Parlement",
    "germanCommunity": "Parlement van de Duitstalige Gemeenschap",
}


def aggregate_file(
    name: str,
    filename: str,
    aliases: dict[str, Any],
    current_by_id: dict[str, Any],
    expected_region: str | None = None,
    expected_current_ids: set[str] | None = None,
    allow_e5: bool = False,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any], dict[str, Any]]:
    url = XML_BASE + filename
    payload = base.download(url, ROOT / ".elections-import" / filename)
    root = ET.fromstring(payload)
    if root.tag != "election" or root.attrib.get("date", "").startswith("2024-06-09") is False:
        raise SystemExit(f"Unexpected IBZ XML root or date for {filename}: {root.tag} {root.attrib}")

    nodes = [node for node in root if node.attrib.get("description") == "Municipality"]
    aggregates: dict[str, dict[str, Any]] = {}
    seen_old_codes: set[str] = set()
    e5_count = 0
    declared_vote_mismatches = 0
    total_list_records = 0

    for node in nodes:
        old_code = base.map_municipality(node, aliases)
        if old_code == "E5":
            e5_count += 1
            if allow_e5:
                continue
            continue

        current_code = base.MERGER_TO_CURRENT.get(old_code, old_code)
        municipality = current_by_id.get(current_code)
        if municipality is None:
            raise SystemExit(f"{name}: source NIS {old_code} maps to unknown current NIS {current_code}")
        if expected_region is not None and municipality["region"] != expected_region:
            continue
        if expected_current_ids is not None and current_code not in expected_current_ids:
            continue
        if old_code in seen_old_codes:
            raise SystemExit(f"{name}: duplicate municipality result for source NIS {old_code}")
        seen_old_codes.add(old_code)

        list_votes: Counter[str] = Counter()
        list_labels: dict[str, Counter[str]] = defaultdict(Counter)
        list_nodes = [item for group in node.findall("lists") for item in group.findall("list")]
        total_list_records += len(list_nodes)
        for item in list_nodes:
            label = str(item.attrib.get("party", "")).strip()
            votes = base.parse_int(item.attrib.get("votes"))
            if not label or votes < 0:
                raise SystemExit(f"{name}: invalid list result for NIS {old_code}: {item.attrib}")
            list_id = base.slug(label)
            if not list_id:
                raise SystemExit(f"{name}: list label normalizes to empty value: {label!r}")
            list_votes[list_id] += votes
            list_labels[list_id][label] += 1

        valid_votes = sum(list_votes.values())
        if valid_votes <= 0:
            raise SystemExit(f"{name}: no valid list votes for NIS {old_code}")
        declared_valid = base.parse_int(node.attrib.get("valid-votes"))
        if declared_valid != valid_votes:
            declared_vote_mismatches += 1
            raise SystemExit(
                f"{name}: declared valid votes ({declared_valid}) do not match list votes "
                f"({valid_votes}) for NIS {old_code}"
            )
        blank_votes = base.parse_int(node.attrib.get("blank-votes"))

        current = aggregates.setdefault(current_code, {
            "validVotes": 0,
            "blankVotes": 0,
            "lists": Counter(),
            "labels": defaultdict(Counter),
            "sourceMunicipalityCount": 0,
        })
        current["validVotes"] += valid_votes
        current["blankVotes"] += blank_votes
        current["sourceMunicipalityCount"] += 1
        for list_id, votes in list_votes.items():
            current["lists"][list_id] += votes
            current["labels"][list_id].update(list_labels[list_id])

    if expected_current_ids is not None and set(aggregates) != expected_current_ids:
        missing = sorted(expected_current_ids - set(aggregates))
        extra = sorted(set(aggregates) - expected_current_ids)
        raise SystemExit(f"{name}: coverage mismatch; missing={missing[:15]}, extra={extra[:15]}")

    if expected_region is not None:
        expected_old_codes = {
            code for code in aliases["validCodes"]
            if current_by_id[base.MERGER_TO_CURRENT.get(code, code)]["region"] == expected_region
        }
        if seen_old_codes != expected_old_codes:
            missing = sorted(expected_old_codes - seen_old_codes)
            extra = sorted(seen_old_codes - expected_old_codes)
            raise SystemExit(f"{name}: source coverage mismatch; missing={missing[:15]}, extra={extra[:15]}")

    if name == "european":
        if e5_count != 12:
            raise SystemExit(f"European election: expected 12 E5 special centres, found {e5_count}")
        if seen_old_codes != aliases["validCodes"]:
            missing = sorted(aliases["validCodes"] - seen_old_codes)
            raise SystemExit(f"European election: expected 581 source municipalities; missing={missing[:15]}")
        if set(aggregates) != set(current_by_id):
            raise SystemExit("European election does not cover all current municipalities.")

    output: dict[str, dict[str, Any]] = {}
    for current_code, aggregate in aggregates.items():
        valid_votes = int(aggregate["validVotes"])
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
        if not lists:
            raise SystemExit(f"{name}: no list results for current NIS {current_code}")
        blank_votes = int(aggregate["blankVotes"])
        output[current_code] = {
            "validVotes": valid_votes,
            "blankVotes": blank_votes,
            "blankShare": round(blank_votes / (valid_votes + blank_votes) * 100, 1)
            if valid_votes + blank_votes > 0 else None,
            "lists": lists,
            "leadingListId": lists[0]["id"],
            "leadingListShare": lists[0]["share"],
            "sourceMunicipalityCount": aggregate["sourceMunicipalityCount"],
        }
        if sum(item["votes"] for item in lists) != valid_votes:
            raise SystemExit(f"{name}: list votes do not reconcile for current NIS {current_code}")

    metadata = {
        "name": name,
        "sourceFile": url,
        "sourceNodeCount": len(nodes),
        "e5SpecialCentresExcluded": e5_count,
        "sourceMunicipalityCount": len(seen_old_codes),
        "currentMunicipalityCount": len(output),
        "listRecordCount": total_list_records,
        "declaredValidVoteMismatches": declared_vote_mismatches,
        "validVotes": sum(item["validVotes"] for item in output.values()),
    }
    preview = {
        "name": name,
        "file": filename,
        "bytes": len(payload),
        "sourceNodeCount": len(nodes),
        "e5SpecialCentresExcluded": e5_count,
        "sourceMunicipalityCount": len(seen_old_codes),
        "currentMunicipalityCount": len(output),
        "listRecordCount": total_list_records,
        "declaredValidVoteMismatches": declared_vote_mismatches,
    }
    print(
        f"{name}: {len(seen_old_codes)} source municipalities -> {len(output)} current municipalities; "
        f"E5 excluded={e5_count}; list records={total_list_records}"
    )
    return output, metadata, preview


def main() -> None:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    current_by_id = {str(item["id"]).zfill(5): item for item in municipalities}
    if len(current_by_id) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(current_by_id)}")

    refnis_bytes = base.download(
        base.REFNIS_URL,
        base.REFNIS_PATH,
    )
    aliases = base.build_aliases(base.REFNIS_PATH)[2024]
    mapped_codes = {
        base.MERGER_TO_CURRENT.get(code, code)
        for code in aliases["validCodes"]
    }
    if mapped_codes != set(current_by_id):
        raise SystemExit("Statbel REFNIS plus merger crosswalk does not yield the current 565 municipalities.")

    all_current = set(current_by_id)
    regions = {
        region: {code for code, item in current_by_id.items() if item["region"] == region}
        for region in ("Vlaanderen", "Wallonië", "Brussel")
    }

    european, european_meta, european_preview = aggregate_file(
        "european", FILES["european"], aliases, current_by_id,
        expected_current_ids=all_current, allow_e5=True,
    )
    flanders, flanders_meta, flanders_preview = aggregate_file(
        "flanders", FILES["flanders"], aliases, current_by_id,
        expected_region="Vlaanderen", expected_current_ids=regions["Vlaanderen"],
    )
    wallonia, wallonia_meta, wallonia_preview = aggregate_file(
        "wallonia", FILES["wallonia"], aliases, current_by_id,
        expected_region="Wallonië", expected_current_ids=regions["Wallonië"],
    )
    brussels, brussels_meta, brussels_preview = aggregate_file(
        "brussels", FILES["brussels"], aliases, current_by_id,
        expected_region="Brussel", expected_current_ids=regions["Brussel"],
    )
    german, german_meta, german_preview = aggregate_file(
        "germanCommunity", FILES["germanCommunity"], aliases, current_by_id,
    )
    if len(german) != 9:
        raise SystemExit(f"Expected 9 German Community Parliament municipalities, found {len(german)}")
    if any(current_by_id[code]["region"] != "Wallonië" for code in german):
        raise SystemExit("German Community Parliament results include municipalities outside Wallonia.")
    if set(flanders) | set(wallonia) | set(brussels) != all_current:
        raise SystemExit("Regional parliament results do not cover all 565 current municipalities.")
    if (set(flanders) & set(wallonia)) or (set(flanders) & set(brussels)) or (set(wallonia) & set(brussels)):
        raise SystemExit("Regional parliament results overlap between the three regional groups.")

    rows = []
    for code, municipality in sorted(current_by_id.items()):
        if municipality["region"] == "Vlaanderen":
            regional = {"parliament": PARLIAMENT_NAMES["flanders"], **flanders[code]}
        elif municipality["region"] == "Wallonië":
            regional = {"parliament": PARLIAMENT_NAMES["wallonia"], **wallonia[code]}
        else:
            regional = {"parliament": PARLIAMENT_NAMES["brussels"], **brussels[code]}
        row = {
            "id": code,
            "name": municipality["name"],
            "european": european[code],
            "regional": regional,
        }
        if code in german:
            row["germanCommunity"] = {
                "parliament": PARLIAMENT_NAMES["germanCommunity"],
                **german[code],
            }
        rows.append(row)

    result = {
        "metadata": {
            "datasetId": "2024-european-and-regional-parliament-elections",
            "title": "Europese en regionale parlementsverkiezingen 2024 per huidige gemeente",
            "publisher": "FOD Binnenlandse Zaken / IBZ",
            "sourcePage": "https://verkiezingsresultaten.belgium.be/nl/XmlOverview/Index",
            "license": "IBZ has waived all copyright or related rights to the official election results, to the extent permitted by law (public-domain dedication).",
            "attribution": "Official election results: FOD Binnenlandse Zaken / IBZ.",
            "refnisFile": base.REFNIS_URL,
            "refnisDownloadBytes": len(refnis_bytes),
            "electionDate": "2024-06-09",
            "european": european_meta,
            "regional": [flanders_meta, wallonia_meta, brussels_meta],
            "germanCommunity": german_meta,
            "geography": "Source municipalities are mapped to current 2025 REFNIS municipality codes using the official Statbel crosswalk. The Flemish Parliament XML also contains Brussels municipalities; those are excluded from the Flemish regional layer and represented by Brussels Parliament results instead.",
            "method": "Party/list votes are summed across source municipalities that merged into a current municipality. Party vote shares use the sum of all list votes as denominator. The 12 E5 special voting centres in the European XML are excluded. The German-speaking Community Parliament results are retained as an additional detail for its 9 municipalities; the regional layer uses Walloon Parliament results for Walloon municipalities.",
            "recordCount": len(rows),
            "retrievedAt": datetime.now(timezone.utc).isoformat(),
        },
        "municipalities": rows,
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    preview = {
        "sourcePage": result["metadata"]["sourcePage"],
        "retrievedAt": result["metadata"]["retrievedAt"],
        "refnisDownloadBytes": len(refnis_bytes),
        "recordCount": len(rows),
        "currentRegionCounts": {region: len(codes) for region, codes in regions.items()},
        "european": european_preview,
        "regional": [flanders_preview, wallonia_preview, brussels_preview],
        "germanCommunity": german_preview,
        "all565HaveEuropeanAndRegionalResults": all(
            bool(row.get("european")) and bool(row.get("regional")) for row in rows
        ),
        "germanCommunityMunicipalityCount": len(german),
    }
    PREVIEW_PATH.parent.mkdir(parents=True, exist_ok=True)
    PREVIEW_PATH.write_text(json.dumps(preview, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Validated {len(rows)} municipalities for European and regional elections.")
    print(f"Output: {OUTPUT_PATH.relative_to(ROOT)} ({OUTPUT_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
