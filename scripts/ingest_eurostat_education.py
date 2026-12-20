#!/usr/bin/env python3
"""Import annual Eurostat education indicators for Belgian NUTS1/NUTS2 geographies."""
from __future__ import annotations

import json
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
YEARS = tuple(range(2013, 2026))

REGIONS = {
    "BE1": {"name": "Brussel", "region": "Brussel", "level": "region"},
    "BE2": {"name": "Vlaanderen", "region": "Vlaanderen", "level": "region"},
    "BE3": {"name": "Wallonië", "region": "Wallonië", "level": "region"},
}
PROVINCES = {
    "BE21": {"name": "Antwerpen", "regionCode": "BE2"},
    "BE22": {"name": "Limburg", "regionCode": "BE2"},
    "BE23": {"name": "Oost-Vlaanderen", "regionCode": "BE2"},
    "BE24": {"name": "West-Vlaanderen", "regionCode": "BE2"},
    "BE25": {"name": "Vlaams-Brabant", "regionCode": "BE2"},
    "BE31": {"name": "Waals-Brabant", "regionCode": "BE3"},
    "BE32": {"name": "Henegouwen", "regionCode": "BE3"},
    "BE33": {"name": "Luik", "regionCode": "BE3"},
    "BE34": {"name": "Luxemburg", "regionCode": "BE3"},
    "BE35": {"name": "Namen", "regionCode": "BE3"},
}
GEOGRAPHIES = {**REGIONS, **PROVINCES}
PROVINCE_CODE_BY_NAME = {
    "Antwerpen": "BE21",
    "Limburg": "BE22",
    "Oost-Vlaanderen": "BE23",
    "West-Vlaanderen": "BE24",
    "Vlaams-Brabant": "BE25",
    "Waals-Brabant": "BE31",
    "Henegouwen": "BE32",
    "Luik": "BE33",
    "Luxemburg": "BE34",
    "Namen": "BE35",
}

DATASET_PARAMS = {
    "attainment": ("edat_lfse_04", {"age": "Y25-64", "sex": "T", "unit": "PC"}, "isced11"),
    "earlyLeavers": ("edat_lfse_16", {"age": "Y18-24", "sex": "T", "unit": "PC"}, None),
    "lifelongLearning": ("trng_lfse_04", {"age": "Y25-64", "sex": "T", "unit": "PC"}, None),
    "enrolmentByLevel": ("educ_uoe_enra11", {"sex": "T"}, "isced11"),
    "enrolmentByAge": ("educ_uoe_enra12", {"sex": "T"}, "age"),
    "orientation": ("educ_uoe_enra13", {}, "isced11"),
    "participationByAge": ("educ_uoe_enra14", {}, "age"),
    "participationByLevel": ("educ_uoe_enra15", {}, "isced11"),
    "tertiaryStudentConcentration": ("educ_uoe_enrt05", {}, None),
}

ATTAINMENT_CODES = {"ED0-2": "low", "ED3_4": "medium", "ED5-8": "high"}
LEVEL_CODES = {
    "ED02-8": "prePrimaryToTertiary",
    "ED1": "primary",
    "ED2": "lowerSecondary",
    "ED3": "upperSecondary",
    "ED4": "postSecondaryNonTertiary",
    "ED5": "shortCycleTertiary",
    "ED6": "bachelor",
    "ED7": "master",
    "ED8": "doctoral",
}
AGE_BANDS = {
    "under3": ["Y_LT3"],
    "age3to5": ["Y3", "Y4", "Y5"],
    "age6to11": ["Y6", "Y7", "Y8", "Y9", "Y10", "Y11"],
    "age12to14": ["Y12", "Y13", "Y14"],
    "age15to17": ["Y15", "Y16", "Y17"],
    "age18to24": ["Y18", "Y19", "Y20-24"],
    "age25to39": ["Y25-29", "Y30-34", "Y35-39"],
    "age40plus": ["Y_GE40"],
    "unknown": ["UNK"],
}
ORIENTATION_CODES = {
    "lowerSecondaryGeneral": "ED24",
    "lowerSecondaryVocational": "ED25",
    "upperSecondaryGeneral": "ED34",
    "upperSecondaryVocational": "ED35",
    "postSecondaryGeneral": "ED44",
    "postSecondaryVocational": "ED45",
    "shortCycleTertiaryGeneral": "ED54",
    "shortCycleTertiaryVocational": "ED55",
}
PARTICIPATION_AGE_CODES = {
    "age4": "Y4",
    "age15to24": "Y15-24",
    "age17": "Y17",
    "age20to24": "Y20-24",
}
PARTICIPATION_LEVEL_CODES = {
    "prePrimaryToTertiary": "ED02-8",
    "primaryLowerSecondary": "ED1_2",
    "tertiary": "ED5-8",
}


def fetch_json(dataset: str, geo: str, params: dict[str, str]) -> dict:
    query = urlencode({"geo": geo, **params, "lang": "en"})
    url = f"{API}{dataset}?{query}"
    last_error = None
    for attempt in range(4):
        request = Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0", "Accept": "application/json"})
        try:
            with urlopen(request, timeout=90) as response:
                return json.loads(response.read())
        except (HTTPError, URLError, TimeoutError) as exc:
            last_error = exc
            if isinstance(exc, HTTPError) and exc.code not in (429, 500, 502, 503, 504):
                raise
            if attempt < 3:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"Eurostat request failed for {dataset}/{geo}: {last_error}")


def decode_jsonstat(data: dict):
    dimensions = data["id"]
    sizes = [int(size) for size in data["size"]]
    dimension_data = data["dimension"]
    reverse_indices = {}
    for dimension in dimensions:
        index = dimension_data[dimension]["category"]["index"]
        reverse_indices[dimension] = {int(position): code for code, position in index.items()}

    raw_values = data.get("value") or {}
    if isinstance(raw_values, list):
        values = {str(index): value for index, value in enumerate(raw_values) if value is not None}
    else:
        values = raw_values
    status = data.get("status") or {}

    for flat_key, raw_value in values.items():
        remainder = int(flat_key)
        coordinates = [0] * len(sizes)
        for index in range(len(sizes) - 1, -1, -1):
            size = sizes[index]
            if size <= 0:
                raise ValueError(f"Empty Eurostat dimension in response: {dimensions}")
            coordinates[index] = remainder % size
            remainder //= size
        codes = {
            dimension: reverse_indices[dimension][coordinates[index]]
            for index, dimension in enumerate(dimensions)
        }
        yield codes, float(raw_value), status.get(str(flat_key))


def extract_series(data: dict, category_dimension: str | None) -> dict[str, list[dict]]:
    result: dict[str, list[dict]] = defaultdict(list)
    for codes, value, flag in decode_jsonstat(data):
        year = int(codes["time"])
        if year not in YEARS or flag == "m":
            continue
        category = codes.get(category_dimension, "total") if category_dimension else "total"
        point = {"year": year, "value": value}
        if flag:
            point["flag"] = flag
        result[category].append(point)
    for series in result.values():
        series.sort(key=lambda point: point["year"])
    return dict(result)


def by_year(series: list[dict]) -> dict[int, dict]:
    return {point["year"]: point for point in series}


def combine_flags(points: list[dict]) -> str | None:
    flags = set("".join(point.get("flag", "") for point in points))
    ordered = "".join(flag for flag in ("b", "d", "e", "p", "u") if flag in flags)
    return ordered or None


def sum_age_band(raw_age: dict[str, list[dict]], codes: list[str]) -> list[dict]:
    lookups = {code: by_year(raw_age.get(code, [])) for code in codes}
    common_years = set(YEARS)
    for lookup in lookups.values():
        common_years &= set(lookup)
    result = []
    for year in sorted(common_years):
        points = [lookup[year] for lookup in lookups.values()]
        point = {"year": year, "value": sum(item["value"] for item in points)}
        flag = combine_flags(points)
        if flag:
            point["flag"] = flag
        result.append(point)
    return result


def map_categories(raw: dict[str, list[dict]], mapping: dict[str, str]) -> dict[str, list[dict]]:
    return {output: raw.get(source, []) for output, source in mapping.items()}


def build_geography(code: str, meta: dict, responses: dict) -> dict:
    attainment_raw = responses["attainment"]
    level_raw = responses["enrolmentByLevel"]
    age_raw = responses["enrolmentByAge"]
    orientation_raw = responses["orientation"]

    attainment = {
        output: attainment_raw.get(source, [])
        for source, output in ATTAINMENT_CODES.items()
    }
    enrolment_by_level = {
        output: level_raw.get(source, [])
        for source, output in LEVEL_CODES.items()
    }
    enrolment_by_age = {
        band: sum_age_band(age_raw, codes)
        for band, codes in AGE_BANDS.items()
    }
    orientation = map_categories(orientation_raw, ORIENTATION_CODES)

    return {
        "id": code,
        "name": meta["name"],
        "level": meta["level"],
        **({"regionCode": meta["regionCode"]} if "regionCode" in meta else {}),
        "attainment": attainment,
        "earlyLeavers": responses["earlyLeavers"].get("total", []),
        "lifelongLearning": responses["lifelongLearning"].get("total", []),
        "enrolmentByLevel": enrolment_by_level,
        "enrolmentByAge": enrolment_by_age,
        "orientation": orientation,
        "participationByAge": map_categories(responses.get("participationByAge", {}), PARTICIPATION_AGE_CODES),
        "participationByLevel": map_categories(responses.get("participationByLevel", {}), PARTICIPATION_LEVEL_CODES),
        "tertiaryStudentConcentration": responses["tertiaryStudentConcentration"].get("total", []),
    }


def validate_geography(geography: dict) -> None:
    for key in ("low", "medium", "high"):
        if len(geography["attainment"][key]) < 8:
            raise ValueError(f"Insufficient attainment observations: {geography['id']} {key}")
    if geography["level"] == "region":
        for key in ("earlyLeavers", "lifelongLearning"):
            if len(geography[key]) < 8:
                raise ValueError(f"Insufficient regional LFS observations: {geography['id']} {key}")
    # Provincial EU-LFS estimates can be suppressed or too sparse; preserve only the published observations.
    # The application falls back to the directly published NUTS1 region series when a provincial series is sparse.
    for key in ("prePrimaryToTertiary", "primary", "lowerSecondary", "upperSecondary", "postSecondaryNonTertiary", "shortCycleTertiary", "bachelor", "master", "doctoral"):
        if len(geography["enrolmentByLevel"][key]) < 8:
            raise ValueError(f"Insufficient enrolment-by-level observations: {geography['id']} {key}")
    for key in ("under3", "age3to5", "age6to11", "age12to14", "age15to17", "age18to24", "age25to39", "age40plus"):
        if len(geography["enrolmentByAge"][key]) < 8:
            raise ValueError(f"Insufficient enrolment-by-age observations: {geography['id']} {key}")
    for key in ("upperSecondaryGeneral", "upperSecondaryVocational"):
        if len(geography["orientation"][key]) < 8:
            raise ValueError(f"Insufficient study-orientation observations: {geography['id']} {key}")
    if len(geography["tertiaryStudentConcentration"]) < 8:
        raise ValueError(f"Insufficient tertiary concentration observations: {geography['id']}")
    if geography["level"] == "region":
        for key in PARTICIPATION_AGE_CODES:
            if len(geography["participationByAge"][key]) < 8:
                raise ValueError(f"Insufficient age participation observations: {geography['id']} {key}")
        for key in PARTICIPATION_LEVEL_CODES:
            if len(geography["participationByLevel"][key]) < 8:
                raise ValueError(f"Insufficient level participation observations: {geography['id']} {key}")


def main() -> None:
    tasks = []
    for geo in GEOGRAPHIES:
        for key, (dataset, params, _) in DATASET_PARAMS.items():
            if key in ("participationByAge", "participationByLevel") and geo not in REGIONS:
                continue
            tasks.append((key, geo, dataset, params))

    responses: dict[str, dict[str, dict]] = defaultdict(dict)
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {
            executor.submit(fetch_json, dataset, geo, params): (key, geo, dataset)
            for key, geo, dataset, params in tasks
        }
        for future in as_completed(futures):
            key, geo, dataset = futures[future]
            data = future.result()
            category_dimension = DATASET_PARAMS[key][2]
            responses[geo][key] = extract_series(data, category_dimension)

    regions = {}
    provinces = {}
    for code, meta in REGIONS.items():
        geography = build_geography(code, meta, responses[code])
        validate_geography(geography)
        regions[code] = geography
    for code, meta in PROVINCES.items():
        geography = build_geography(code, {**meta, "level": "province"}, responses[code])
        validate_geography(geography)
        provinces[code] = geography

    output = {
        "metadata": {
            "referenceYears": list(YEARS),
            "latestLfsYear": 2025,
            "latestUoeYear": 2024,
            "geographyNote": "Direct Eurostat NUTS1 values are used for the 3 Belgian regions (BE1–BE3); NUTS2 values are used for the 10 provinces (BE21–BE35). No municipality or Community-level values are published in these harmonised tables.",
            "residenceNote": "Educational attainment, early-leaver and lifelong-learning indicators are EU-LFS estimates for people living in private households in the region. UOE enrolment, age, programme-orientation and tertiary-concentration indicators refer to educational institutions located in the region, not to the municipality or region where each student lives.",
            "lfsNote": "EU-LFS is a household sample survey. Provincial estimates can be less precise than regional estimates. Eurostat observation flags are preserved on every point.",
            "uoeNote": "UOE enrolment counts are administrative education statistics. The latest available Belgian observations in the selected regional tables are generally 2024; 2025 is not yet available for these measures.",
            "ageBandNote": "Student age bands are derived by summing mutually exclusive Eurostat age categories: under 3 = Y_LT3; 3–5 = Y3+Y4+Y5; 6–11 = Y6–Y11; 12–14 = Y12–Y14; 15–17 = Y15–Y17; 18–24 = Y18+Y19+Y20-24; 25–39 = Y25-29+Y30-34+Y35-39; 40+ = Y_GE40. Overlapping single-year categories are not counted again.",
            "levelNote": "The annual enrolment-level series uses the directly published pre-primary-to-tertiary total (ED02-8) and the published ISCED levels 1–8. Early childhood educational development (ED0) is not consistently available as an annual Belgian regional series and is not presented as one.",
            "orientationNote": "General/vocational orientation percentages are taken directly from the Eurostat distribution table by ISCED level. Some level/geography combinations are not published in every year; missing observations are left missing.",
            "participationNote": "Eurostat participation rates by selected age groups and education levels are available at NUTS1 region level only.",
            "concentrationNote": "The tertiary-student concentration ratio compares a region's share of tertiary students with its share of the population. Values above 1 indicate a concentration of tertiary students above the region's population share; this is not a student–teacher ratio.",
            "capacityNote": "The Eurostat student/teacher ratio table (educ_uoe_perp04) returned no Belgian NUTS1/NUTS2 observations. Comparable regional institution counts and staff-capacity series are therefore deferred rather than inferred.",
            "flagLabels": {
                "b": "Break in time series",
                "d": "Definition differs (see Eurostat metadata)",
                "m": "Missing value (not stored as an observation)",
            },
            "sourceUrl": "https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Education_and_training_statistics_at_regional_level",
            "metadataUrl": "https://ec.europa.eu/eurostat/cache/metadata/en/educ_uoe_enr_esms.htm",
            "license": "European Commission reuse policy; acknowledge Eurostat as the source.",
            "licenseUrl": "https://ec.europa.eu/info/legal-notice_en",
            "datasets": {
                "attainment": "edat_lfse_04",
                "earlyLeavers": "edat_lfse_16",
                "lifelongLearning": "trng_lfse_04",
                "enrolmentByLevel": "educ_uoe_enra11",
                "enrolmentByAge": "educ_uoe_enra12",
                "orientation": "educ_uoe_enra13",
                "participationByAge": "educ_uoe_enra14",
                "participationByLevel": "educ_uoe_enra15",
                "tertiaryStudentConcentration": "educ_uoe_enrt05",
            },
        },
        "regions": regions,
        "provinces": provinces,
    }
    path = Path(__file__).resolve().parents[1] / "src/data/generated/eurostat-education.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Imported Eurostat education data for {len(regions)} regions and {len(provinces)} provinces.")
    print("LFS: attainment, early leavers and lifelong learning. UOE: enrolment by level/age, study orientation, participation and tertiary concentration.")


if __name__ == "__main__":
    main()
