#!/usr/bin/env python3
"""Import GTFS stop locations for De Lijn, MIVB/STIB and TEC; no timetable data."""
from __future__ import annotations

import csv
import io
import json
import re
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

from shapely.geometry import Point, shape
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
BOUNDARIES_PATH = ROOT / "public/data/municipalities.geojson"
STOPS_OUTPUT = ROOT / "public/data/transit-stops.json"
COUNTS_OUTPUT = ROOT / "src/data/generated/transit-stop-counts.json"
API_BASE = "https://opendata-discovery-gtfs-static.api.production.belgianmobility.io/api/gtfs/feed"
BELGIUM_BOUNDS = (2.4, 49.4, 6.5, 51.6)
OPERATORS = {
    "delijn": {"label": "De Lijn", "feed": "delijn"},
    "stibmivb": {"label": "MIVB/STIB", "feed": "stibmivb"},
    "tec": {"label": "TEC", "feed": "tec"},
}
COLOURS = {"delijn": "#2878c8", "stibmivb": "#009b70", "tec": "#e45151"}


def download_feed(operator: str) -> tuple[bytes, str, str | None]:
    url = f"{API_BASE}/{operator}/static"
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "BelgiumInsight-data-ingestion/1.0",
            "Accept": "application/zip, application/octet-stream, */*",
        },
    )
    with urllib.request.urlopen(request, timeout=240) as response:
        if response.status != 200:
            raise SystemExit(f"{operator} GTFS feed returned HTTP {response.status}")
        payload = response.read()
        content_type = response.headers.get("Content-Type", "")
        last_modified = response.headers.get("Last-Modified")
    if not payload.startswith(b"PK"):
        raise SystemExit(
            f"{operator} feed did not return a ZIP archive (Content-Type: {content_type}, "
            f"first bytes: {payload[:40]!r})"
        )
    return payload, url, last_modified


def find_stops_file(archive: zipfile.ZipFile) -> str:
    candidates = [name for name in archive.namelist() if name.lower().endswith("stops.txt")]
    if not candidates:
        raise SystemExit("GTFS archive does not contain stops.txt")
    return min(candidates, key=lambda name: (name.count("/"), len(name)))


def parse_feed(operator: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    payload, url, last_modified = download_feed(operator)
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        stops_path = find_stops_file(archive)
        raw = archive.read(stops_path)
        feed_info_path = next(
            (name for name in archive.namelist() if name.lower().endswith("feed_info.txt")),
            None,
        )
        feed_version = None
        if feed_info_path:
            feed_info_text = archive.read(feed_info_path).decode("utf-8-sig")
            feed_info_reader = csv.DictReader(io.StringIO(feed_info_text))
            feed_info_row = next(feed_info_reader, None)
            if feed_info_row:
                feed_version = str(feed_info_row.get("feed_version", "")).strip() or None
    feed_update_date = None
    if feed_version:
        version_date = re.search(r"(20\d{6})", feed_version)
        if version_date:
            try:
                feed_update_date = datetime.strptime(version_date.group(1), "%Y%m%d").date().isoformat()
            except ValueError:
                feed_update_date = None
    elif last_modified:
        try:
            feed_update_date = parsedate_to_datetime(last_modified).date().isoformat()
        except (TypeError, ValueError, OverflowError):
            feed_update_date = None
    if not feed_update_date:
        feed_update_date = datetime.now(timezone.utc).date().isoformat()
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    required = {"stop_id", "stop_name", "stop_lat", "stop_lon"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise SystemExit(f"{operator}: stops.txt missing required columns: {reader.fieldnames}")

    rows = list(reader)
    parent_ids = {
        str(row.get("parent_station", "")).strip()
        for row in rows
        if str(row.get("parent_station", "")).strip()
    }
    selected = []
    excluded_location_type = 0
    excluded_outside_belgium = 0
    seen_ids = set()
    min_lon, min_lat, max_lon, max_lat = BELGIUM_BOUNDS

    for row in rows:
        stop_id = str(row.get("stop_id", "")).strip()
        name = str(row.get("stop_name", "")).strip()
        if not stop_id or not name:
            continue
        if stop_id in seen_ids:
            raise SystemExit(f"{operator}: duplicate stop_id {stop_id}")
        seen_ids.add(stop_id)
        location_type_text = str(row.get("location_type", "")).strip()
        location_type = int(location_type_text) if location_type_text else 0
        if location_type == 1 and stop_id in parent_ids:
            excluded_location_type += 1
            continue
        if location_type not in (0, 1):
            excluded_location_type += 1
            continue
        try:
            lat = float(row.get("stop_lat", ""))
            lon = float(row.get("stop_lon", ""))
        except (TypeError, ValueError):
            continue
        if not (min_lat <= lat <= max_lat and min_lon <= lon <= max_lon):
            excluded_outside_belgium += 1
            continue
        selected.append({
            "sourceId": stop_id,
            "name": name,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "locationType": location_type,
            "parentStation": str(row.get("parent_station", "")).strip() or None,
        })

    if len(selected) < 100:
        raise SystemExit(f"{operator}: unexpectedly few Belgian stop locations: {len(selected)}")
    metadata = {
        "operator": operator,
        "operatorLabel": OPERATORS[operator]["label"],
        "feedUrl": url,
        "feedUpdateDate": feed_update_date,
        "feedVersion": feed_version,
        "lastModified": last_modified,
        "zipBytes": len(payload),
        "stopsFile": stops_path,
        "sourceStopRows": len(rows),
        "selectedBelgianLocations": len(selected),
        "excludedLocationTypes": excluded_location_type,
        "excludedOutsideBelgium": excluded_outside_belgium,
    }
    print(
        f"{operator}: {len(rows)} source rows; {len(selected)} selected Belgian locations; "
        f"{excluded_location_type} parent/unsupported location types excluded; "
        f"{excluded_outside_belgium} outside Belgium."
    )
    return selected, metadata


def main() -> None:
    municipality_file = json.loads(BOUNDARIES_PATH.read_text(encoding="utf-8"))
    municipality_ids = []
    municipality_shapes = []
    for feature in municipality_file["features"]:
        municipality_ids.append(str(feature["properties"]["id"]).zfill(5))
        municipality_shapes.append(shape(feature["geometry"]))
    if len(set(municipality_ids)) != 565:
        raise SystemExit(f"Expected 565 municipal polygons, found {len(set(municipality_ids))}")

    tree = STRtree(municipality_shapes)
    all_stops = []
    operator_metadata = []
    counts: dict[str, Counter[str]] = {
        municipality_id: Counter() for municipality_id in municipality_ids
    }
    unassigned_by_operator = Counter()
    coordinate_groups: dict[tuple[str, float, float], dict[str, Any]] = {}

    for operator, config in OPERATORS.items():
        rows, metadata = parse_feed(operator)
        operator_metadata.append(metadata)
        for row in rows:
            point = Point(row["lon"], row["lat"])
            candidates = tree.query(point)
            matches = [
                int(index)
                for index in candidates
                if municipality_shapes[int(index)].covers(point)
            ]
            municipality_id = municipality_ids[matches[0]] if len(matches) == 1 else None
            if municipality_id:
                counts[municipality_id][operator] += 1
            else:
                unassigned_by_operator[operator] += 1

            key = (operator, round(row["lon"], 5), round(row["lat"], 5))
            grouped = coordinate_groups.get(key)
            if grouped is None:
                coordinate_groups[key] = {
                    "id": f"{operator}:{row['sourceId']}",
                    "name": row["name"],
                    "operator": operator,
                    "operatorLabel": config["label"],
                    "lat": row["lat"],
                    "lon": row["lon"],
                    "municipalityId": municipality_id,
                    "stopCount": 1,
                }
            else:
                grouped["stopCount"] += 1
                if grouped["municipalityId"] != municipality_id:
                    grouped["municipalityId"] = None

    for grouped in coordinate_groups.values():
        all_stops.append(grouped)
    all_stops.sort(key=lambda item: (item["operator"], item["name"].casefold(), item["id"]))

    source_stop_count = sum(item["selectedBelgianLocations"] for item in operator_metadata)
    if source_stop_count < 1000 or len(all_stops) < 500:
        raise SystemExit(
            f"Unexpectedly small national stop dataset: {source_stop_count} source rows, "
            f"{len(all_stops)} unique map locations"
        )
    if sum(counts[code].total() for code in municipality_ids) + sum(unassigned_by_operator.values()) != source_stop_count:
        raise SystemExit("Municipality-assigned and unassigned stop counts do not reconcile to source rows.")

    retrieved_at = datetime.now(timezone.utc).isoformat()
    attribution_names = {"delijn": "De Lijn", "stibmivb": "STIB-MIVB", "tec": "LETEC"}
    attribution = "; ".join(
        f"Source: {attribution_names[item['operator']]} – Open Data – {item['feedUpdateDate']}"
        for item in operator_metadata
    ) + ". Data accessed via the Belgian Mobility Open Data Portal."
    metadata = {
        "publisher": "De Lijn; STIB-MIVB; LETEC, distributed via the Belgian Mobility Open Data Portal",
        "license": "Creative Commons Attribution 4.0 International (CC BY 4.0)",
        "attribution": attribution,
        "sourcePage": "https://data.belgianmobility.io/",
        "apiDocumentation": "https://docs.mobilitydata.be/",
        "referenceGeography": "2025 Belgian municipality boundaries (565 municipalities)",
        "method": "Only stops.txt is imported. Stop/platform locations (location_type 0) and parent stations without child platforms (location_type 1) are retained. Parent stations with child platforms, entrances, generic nodes, boarding areas and out-of-Belgium locations are excluded. Identical coordinates within an operator are combined for map rendering; source stop counts remain available per municipality.",
        "scope": "Stop locations only. No routes, trips, stop_times, calendars, timetables or journey-planning data are imported.",
        "retrievedAt": retrieved_at,
        "sourceStopCount": source_stop_count,
        "uniqueMapLocationCount": len(all_stops),
        "unassignedStopCount": sum(unassigned_by_operator.values()),
        "operators": operator_metadata,
    }
    stops_output = {"metadata": metadata, "stops": all_stops}
    STOPS_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    STOPS_OUTPUT.write_text(
        json.dumps(stops_output, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )

    counts_output = {
        "metadata": {
            "datasetId": "belgian-transit-stops",
            "publisher": metadata["publisher"],
            "license": metadata["license"],
            "referenceGeography": metadata["referenceGeography"],
            "retrievedAt": retrieved_at,
            "sourceStopCount": source_stop_count,
            "assignedStopCount": sum(counts[code].total() for code in municipality_ids),
            "unassignedStopCount": sum(unassigned_by_operator.values()),
            "operators": metadata["operators"],
        },
        "municipalities": [
            {
                "id": code,
                "total": counts[code].total(),
                "delijn": counts[code]["delijn"],
                "stibmivb": counts[code]["stibmivb"],
                "tec": counts[code]["tec"],
            }
            for code in sorted(municipality_ids)
        ],
    }
    COUNTS_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    COUNTS_OUTPUT.write_text(
        json.dumps(counts_output, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )

    print(f"Source stop locations: {source_stop_count}")
    print(f"Unique map locations after coordinate aggregation: {len(all_stops)}")
    print(f"Assigned to municipality: {counts_output['metadata']['assignedStopCount']}")
    print(f"Unassigned: {counts_output['metadata']['unassignedStopCount']}")
    print(f"Map output: {STOPS_OUTPUT.relative_to(ROOT)} ({STOPS_OUTPUT.stat().st_size:,} bytes)")
    print(f"Count output: {COUNTS_OUTPUT.relative_to(ROOT)} ({COUNTS_OUTPUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
