#!/usr/bin/env python3
"""Inspect Eurostat education datasets for annual Belgian NUTS2 coverage."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.request import Request, urlopen

BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
DATASETS = {
    "attainment_province": "edat_lfse_04?geo=BE21&age=Y25-64&sex=T&unit=PC&lang=en",
    "attainment_region": "edat_lfse_04?geo=BE2&age=Y25-64&sex=T&unit=PC&lang=en",
    "early_leavers_province": "edat_lfse_16?geo=BE21&age=Y18-24&sex=T&unit=PC&lang=en",
    "early_leavers_region": "edat_lfse_16?geo=BE2&age=Y18-24&sex=T&unit=PC&lang=en",
    "lifelong_learning_province": "trng_lfse_04?geo=BE21&age=Y25-64&sex=T&unit=PC&lang=en",
    "lifelong_learning_region": "trng_lfse_04?geo=BE2&age=Y25-64&sex=T&unit=PC&lang=en",
    "enrolment_level_province": "educ_uoe_enra11?geo=BE21&sex=T&lang=en",
    "enrolment_level_region": "educ_uoe_enra11?geo=BE2&sex=T&lang=en",
    "enrolment_age_province": "educ_uoe_enra12?geo=BE21&sex=T&lang=en",
    "enrolment_age_region": "educ_uoe_enra12?geo=BE2&sex=T&lang=en",
    "orientation_province": "educ_uoe_enra13?geo=BE21&lang=en",
    "orientation_region": "educ_uoe_enra13?geo=BE2&lang=en",
    "participation_age_region": "educ_uoe_enra14?geo=BE2&lang=en",
    "participation_level_region": "educ_uoe_enra15?geo=BE2&lang=en",
    "tertiary_enrolment_province": "educ_uoe_enrt06?geo=BE21&sex=T&lang=en",
    "tertiary_student_population_ratio_province": "educ_uoe_enrt05?geo=BE21&lang=en",
    "tertiary_student_population_ratio_region": "educ_uoe_enrt05?geo=BE2&lang=en",
    "student_teacher_ratio_province": "educ_uoe_perp04?geo=BE21&lang=en",
    "student_teacher_ratio_region": "educ_uoe_perp04?geo=BE2&lang=en",
} 


def fetch(name: str, query: str):
    url = BASE + query
    request = Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=120) as response:
        payload = response.read()
    Path(f"eurostat-{name}.json").write_bytes(payload)
    data = json.loads(payload)
    dimensions = {}
    for dimension_id in data.get("id", []):
        dimension = data.get("dimension", {}).get(dimension_id, {})
        category = dimension.get("category", {})
        labels = category.get("label", {})
        dimensions[dimension_id] = {
            "size": data.get("size", [])[data["id"].index(dimension_id)],
            "labels": labels,
            "codes": list(category.get("index", {}).keys()),
        }
    return {
        "url": url,
        "id": data.get("id"),
        "size": data.get("size"),
        "valueCount": len(data.get("value", {})) if isinstance(data.get("value"), dict) else len(data.get("value", [])),
        "sampleValues": list(data.get("value", {}).items())[:12] if isinstance(data.get("value"), dict) else data.get("value", [])[:12],
        "dimensions": dimensions,
        "extension": data.get("extension", {}),
    }


def main():
    report = {}
    for name, query in DATASETS.items():
        try:
            report[name] = fetch(name, query)
        except Exception as exc:
            report[name] = {"error": repr(exc)}
    Path("eurostat-education-probe.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
