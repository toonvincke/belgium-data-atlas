#!/usr/bin/env python3
"""Download, simplify and spatially index Infrabel's CC0 railway network."""
from __future__ import annotations

import json
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from shapely.geometry import GeometryCollection, LineString, MultiLineString, Point, box, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
BOUNDARIES_PATH = ROOT / "public/data/municipalities.geojson"
NETWORK_OUTPUT = ROOT / "public/data/infrabel-network.json"
COUNTS_OUTPUT = ROOT / "src/data/generated/infrabel-station-counts.json"

TRACKS_ID = "geosporen"
POINTS_ID = "operationele-punten-van-het-netwerk"
TRACKS_URL = f"https://opendata.infrabel.be/api/explore/v2.1/catalog/datasets/{TRACKS_ID}/exports/geojson"
POINTS_URL = f"https://opendata.infrabel.be/api/explore/v2.1/catalog/datasets/{POINTS_ID}/exports/geojson"
TRACKS_PAGE = f"https://opendata.infrabel.be/explore/dataset/{TRACKS_ID}/information/"
POINTS_PAGE = f"https://opendata.infrabel.be/explore/dataset/{POINTS_ID}/information/"
SIMPLIFY_TOLERANCE = 0.00025


def download_json(url: str) -> tuple[dict[str, Any], int]:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"},
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        if response.status != 200:
            raise SystemExit(f"Infrabel download returned HTTP {response.status}: {url}")
        payload = response.read()
    data = json.loads(payload)
    if not data.get("features"):
        raise SystemExit(f"Infrabel export contains no features: {url}")
    return data, len(payload)


def line_parts(geometry: Any) -> list[LineString]:
    if geometry.is_empty:
        return []
    if isinstance(geometry, LineString):
        return [geometry]
    if isinstance(geometry, MultiLineString):
        return list(geometry.geoms)
    if isinstance(geometry, GeometryCollection):
        return [part for item in geometry.geoms for part in line_parts(item)]
    return []


def round_path(line: LineString) -> list[list[float]]:
    return [[round(float(lon), 5), round(float(lat), 5)] for lon, lat in line.coords]


def main() -> None:
    municipality_file = json.loads(BOUNDARIES_PATH.read_text(encoding="utf-8"))
    municipality_shapes = []
    municipality_ids = []
    for feature in municipality_file["features"]:
        municipality_ids.append(str(feature["properties"]["id"]).zfill(5))
        municipality_shapes.append(shape(feature["geometry"]))
    if len(set(municipality_ids)) != 565:
        raise SystemExit(f"Expected 565 municipal polygons, found {len(set(municipality_ids))}")

    country = unary_union(municipality_shapes)
    tree = STRtree(municipality_shapes)

    tracks, tracks_bytes = download_json(TRACKS_URL)
    points, points_bytes = download_json(POINTS_URL)

    lines_out = []
    status_counts = Counter()
    geometry_counts = Counter()
    for feature in tracks["features"]:
        properties = feature.get("properties") or {}
        status = properties.get("status")
        status_counts[str(status)] += 1
        if status != "In exploitatie":
            continue
        geometry_json = feature.get("geometry")
        if not geometry_json:
            continue
        geometry = shape(geometry_json)
        geometry_counts[geometry.geom_type] += 1
        if geometry.geom_type not in {"LineString", "MultiLineString"}:
            continue

        clipped = geometry.intersection(country)
        simplified = clipped.simplify(SIMPLIFY_TOLERANCE, preserve_topology=True)
        paths = [round_path(part) for part in line_parts(simplified) if len(part.coords) >= 2]
        paths = [path for path in paths if len(path) >= 2]
        if not paths:
            continue

        lines_out.append({
            "id": str(properties.get("id", "")),
            "lineNumber": properties.get("linecnum"),
            "lineCode": properties.get("linecalfa"),
            "trackCode": properties.get("trackcode"),
            "trackName": properties.get("trackname"),
            "paths": paths,
        })

    if len(lines_out) < 800:
        raise SystemExit(f"Too few active main-track geometries after clipping: {len(lines_out)}")

    station_points = []
    counts = Counter()
    unassigned = 0
    ambiguous = 0
    seen_point_ids = set()
    for feature in points["features"]:
        properties = feature.get("properties") or {}
        classification = properties.get("class_en")
        if classification not in {"Station", "Stop in open track"}:
            continue
        geometry_json = feature.get("geometry")
        if not geometry_json or geometry_json.get("type") != "Point":
            continue
        lon, lat = geometry_json["coordinates"][:2]
        point = Point(float(lon), float(lat))
        candidate_indices = tree.query(point)
        matches = [
            int(index)
            for index in candidate_indices
            if municipality_shapes[int(index)].covers(point)
        ]
        municipality_id = None
        if len(matches) == 1:
            municipality_id = municipality_ids[matches[0]]
            counts[municipality_id] += 1
        elif len(matches) > 1:
            ambiguous += 1
            unassigned += 1
        else:
            unassigned += 1

        point_id = str(properties.get("ptcarid", ""))
        if point_id in seen_point_ids:
            raise SystemExit(f"Duplicate Infrabel operational point id: {point_id}")
        seen_point_ids.add(point_id)

        name = (
            properties.get("commercialshortnamedutch")
            or properties.get("shortnamedutch")
            or properties.get("longnamedutch")
            or properties.get("shortnamefrench")
            or point_id
        )
        station_points.append({
            "id": point_id,
            "name": str(name),
            "type": "station" if classification == "Station" else "stop",
            "classification": classification,
            "taftapCode": properties.get("taftapcode"),
            "lon": round(float(lon), 6),
            "lat": round(float(lat), 6),
            "municipalityId": municipality_id,
        })

    if len(station_points) < 700:
        raise SystemExit(f"Too few Infrabel station/stop points: {len(station_points)}")
    if len(station_points) != len(seen_point_ids):
        raise SystemExit("Infrabel station/stop point identifiers are not unique")

    output_metadata = {
        "publisher": "Infrabel",
        "license": "CC0 1.0",
        "attribution": "Source: Infrabel Open Data (geosporen and operational points). CC0 1.0.",
        "tracksSourcePage": TRACKS_PAGE,
        "tracksSourceFile": TRACKS_URL,
        "pointsSourcePage": POINTS_PAGE,
        "pointsSourceFile": POINTS_URL,
        "tracksSourceUpdate": "2026-06-15",
        "pointsSourceUpdate": "2026-10-18",
        "referenceGeography": "2025 Belgian municipality boundaries (565 municipalities)",
        "tracksMethod": f"Only active main tracks are retained, clipped to Belgium's municipality union and simplified with a {SIMPLIFY_TOLERANCE} degree tolerance.",
        "pointsMethod": "Only operational points classified as Station or Stop in open track are retained. Municipality assignment uses point-in-polygon against the current 2025 boundaries; points outside or ambiguous on a border remain unassigned.",
        "locationCaveat": "Infrabel warns that operational-point coordinates can be approximate for large stations (up to 3 km). Use them as indicative map points, not exact platform positions.",
        "retrievedAt": datetime.now(timezone.utc).isoformat(),
        "trackFeatureCount": len(lines_out),
        "stationAndStopCount": len(station_points),
        "stationAndStopAssignedToMunicipality": sum(counts.values()),
        "stationAndStopUnassigned": unassigned,
        "ambiguousBoundaryPoints": ambiguous,
        "statusCounts": dict(status_counts),
        "activeGeometryCounts": dict(geometry_counts),
        "tracksDownloadBytes": tracks_bytes,
        "pointsDownloadBytes": points_bytes,
    }

    network = {"metadata": output_metadata, "lines": lines_out, "stations": station_points}
    NETWORK_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    NETWORK_OUTPUT.write_text(
        json.dumps(network, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )

    counts_output = {
        "metadata": {
            "datasetId": "infrabel-operational-points-by-municipality",
            "publisher": "Infrabel",
            "license": "CC0 1.0",
            "referenceGeography": "2025 Belgian municipality boundaries (565 municipalities)",
            "method": "Count of Infrabel operational points classified as Station or Stop in open track whose indicative point lies inside the municipality polygon.",
            "locationCaveat": output_metadata["locationCaveat"],
            "retrievedAt": output_metadata["retrievedAt"],
            "assignedPointCount": sum(counts.values()),
            "unassignedPointCount": unassigned,
        },
        "municipalities": [
            {"id": code, "stationAndStopCount": int(counts.get(code, 0))}
            for code in sorted(municipality_ids)
        ],
    }
    COUNTS_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    COUNTS_OUTPUT.write_text(
        json.dumps(counts_output, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )

    print(f"Track status counts: {dict(status_counts)}")
    print(f"Active geometry types: {dict(geometry_counts)}")
    print(f"Processed active main-track features: {len(lines_out)}")
    print(f"Operational stations/stops: {len(station_points)}")
    print(f"Assigned to municipality: {sum(counts.values())}; unassigned: {unassigned}; ambiguous: {ambiguous}")
    print(f"Network output: {NETWORK_OUTPUT.relative_to(ROOT)} ({NETWORK_OUTPUT.stat().st_size:,} bytes)")
    print(f"Station-count output: {COUNTS_OUTPUT.relative_to(ROOT)} ({COUNTS_OUTPUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
