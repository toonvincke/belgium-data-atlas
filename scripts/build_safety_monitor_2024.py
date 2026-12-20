#!/usr/bin/env python3
"""Build a curated Safety Monitor 2024 dataset from official Federal Police PDF tables.

The source is a periodic survey, not an annual open-data feed. The official reports
are published as PDFs and the host rejects unattended downloads; this script makes
the manually transcribed table values reproducible and validates every row.
"""
from __future__ import annotations

import json
from pathlib import Path

REGION_PDFS = {
    "Vlaanderen": "https://www.politie.be/statistieken/sites/statspol/files/statistics_files_upload/VMS%20Archive/11_VMS%202024/VMS_2024_nl/02_Gewesten_Provincies/GEWESTVLAAMS_NL_7.5.pdf",
    "Wallonië": "https://www.politie.be/statistieken/sites/statspol/files/statistics_files_upload/VMS%20Archive/11_VMS%202024/VMS_2024_nl/02_Gewesten_Provincies/GEWESTWAALS_NL_7.5.pdf",
    "Brussel": "https://www.politie.be/statistieken/sites/statspol/files/statistics_files_upload/VMS%20Archive/11_VMS%202024/VMS_2024_nl/02_Gewesten_Provincies/GEWESTBRUSSEL_NL_7.5.pdf",
}

# Each row: year, [always, often, sometimes, rarely, never], item-specific n.
REGION_ROWS = {
    "Vlaanderen": {
        "feelingUnsafe": [
            (2018, [0.74, 2.97, 17.98, 46.02, 32.29], 45279),
            (2021, [0.86, 5.30, 26.88, 48.63, 18.34], 31803),
            (2024, [1.07, 5.56, 23.71, 39.89, 29.77], 51549),
        ],
        "avoidPlaces": [
            (2018, [2.07, 5.29, 18.42, 28.74, 45.48], 44493),
            (2021, [2.89, 7.78, 22.03, 28.40, 38.90], 32349),
            (2024, [3.00, 7.23, 20.27, 27.18, 42.32], 50710),
        ],
    },
    "Wallonië": {
        "feelingUnsafe": [
            (2018, [2.28, 5.50, 21.96, 37.41, 32.85], 24695),
            (2021, [2.73, 9.52, 31.19, 39.64, 16.93], 17140),
            (2024, [2.99, 9.78, 27.58, 33.11, 26.53], 27761),
        ],
        "avoidPlaces": [
            (2018, [4.60, 8.40, 21.93, 24.40, 40.67], 24415),
            (2021, [5.00, 10.05, 23.49, 24.86, 36.60], 18077),
            (2024, [4.76, 9.70, 21.24, 24.46, 39.85], 27625),
        ],
    },
    "Brussel": {
        "feelingUnsafe": [
            (2018, [3.16, 7.85, 25.52, 39.59, 23.87], 7884),
            (2021, [4.70, 11.63, 34.70, 36.40, 12.58], 5739),
            (2024, [5.14, 14.01, 32.24, 29.92, 18.68], 9207),
        ],
        "avoidPlaces": [
            (2018, [7.75, 12.12, 26.42, 23.59, 30.12], 7850),
            (2021, [9.11, 14.13, 28.38, 23.55, 24.83], 5962),
            (2024, [10.15, 15.53, 26.13, 22.96, 25.22], 9167),
        ],
    },
}

# Each province row: [always, often, sometimes, rarely, never], item-specific n.
PROVINCE_ROWS = {
    "Antwerpen": {
        "region": "Vlaanderen",
        "feelingUnsafe": ([1.42, 6.05, 24.71, 39.03, 28.79], 14417),
        "avoidPlaces": ([3.68, 8.08, 21.25, 26.48, 40.51], 14211),
    },
    "West-Vlaanderen": {
        "region": "Vlaanderen",
        "feelingUnsafe": ([0.90, 5.32, 21.83, 41.39, 30.56], 9353),
        "avoidPlaces": ([2.81, 7.20, 19.56, 27.37, 43.07], 9168),
    },
    "Oost-Vlaanderen": {
        "region": "Vlaanderen",
        "feelingUnsafe": ([0.98, 6.16, 24.56, 40.46, 27.84], 11917),
        "avoidPlaces": ([3.18, 8.03, 21.63, 27.47, 39.69], 11696),
    },
    "Limburg": {
        "region": "Vlaanderen",
        "feelingUnsafe": ([0.89, 4.82, 23.21, 39.35, 31.73], 6887),
        "avoidPlaces": ([2.69, 7.07, 21.28, 27.28, 41.68], 6773),
    },
    "Vlaams-Brabant": {
        "region": "Vlaanderen",
        "feelingUnsafe": ([0.95, 4.79, 23.33, 39.36, 31.57], 8975),
        "avoidPlaces": ([2.13, 4.95, 16.86, 27.65, 48.41], 8861),
    },
    "Henegouwen": {
        "region": "Wallonië",
        "feelingUnsafe": ([3.78, 11.72, 31.36, 31.89, 21.25], 10261),
        "avoidPlaces": ([5.60, 11.43, 24.41, 25.26, 33.31], 10170),
    },
    "Luik": {
        "region": "Wallonië",
        "feelingUnsafe": ([3.20, 10.24, 26.72, 31.88, 27.97], 8378),
        "avoidPlaces": ([5.21, 10.27, 20.51, 23.51, 40.52], 8367),
    },
    "Luxemburg": {
        "region": "Wallonië",
        "feelingUnsafe": ([2.04, 6.01, 23.77, 34.43, 33.75], 2167),
        "avoidPlaces": ([3.43, 7.29, 18.62, 23.72, 46.94], 2164),
    },
    "Namen": {
        "region": "Wallonië",
        "feelingUnsafe": ([2.04, 8.39, 24.90, 34.99, 29.69], 3817),
        "avoidPlaces": ([3.94, 8.57, 19.33, 23.61, 44.56], 3800),
    },
    "Waals-Brabant": {
        "region": "Wallonië",
        "feelingUnsafe": ([1.68, 6.54, 23.44, 37.23, 31.11], 3137),
        "avoidPlaces": ([2.71, 5.61, 17.04, 25.93, 48.72], 3124),
    },
}

CATEGORIES = ("always", "often", "sometimes", "rarely", "never")


def indicator(values: list[float], sample_n: int, year: int, table_id: str) -> dict:
    if len(values) != 5 or sample_n <= 0:
        raise ValueError(f"Invalid table row: {values}, n={sample_n}")
    total = sum(values)
    if abs(total - 100) > 0.15:
        raise ValueError(f"Response distribution does not sum to 100: {values} ({total})")
    distribution = {key: value for key, value in zip(CATEGORIES, values)}
    return {
        "year": year,
        **distribution,
        "oftenOrAlways": round(values[0] + values[1], 2),
        "sampleN": sample_n,
        "tableId": table_id,
    }


regions = []
for name, metrics in REGION_ROWS.items():
    values = []
    for index, (year, _, _) in enumerate(metrics["feelingUnsafe"]):
        feeling = metrics["feelingUnsafe"][index]
        avoiding = metrics["avoidPlaces"][index]
        if feeling[0] != year or avoiding[0] != year:
            raise ValueError(f"Wave mismatch for {name} in {year}")
        values.append({
            "year": year,
            "feelingUnsafe": indicator(feeling[1], feeling[2], year, "onv A.2.6"),
            "avoidPlaces": indicator(avoiding[1], avoiding[2], year, "onv C.2.1.6"),
        })
    regions.append({"name": name, "values": values})

provinces = []
for name, metrics in PROVINCE_ROWS.items():
    feeling, feeling_n = metrics["feelingUnsafe"]
    avoiding, avoiding_n = metrics["avoidPlaces"]
    provinces.append({
        "name": name,
        "region": metrics["region"],
        "values": [{
            "year": 2024,
            "feelingUnsafe": indicator(feeling, feeling_n, 2024, "onv A.2.10"),
            "avoidPlaces": indicator(avoiding, avoiding_n, 2024, "onv C.2.1.10"),
        }],
    })

payload = {
    "metadata": {
        "source": "Federale Politie — Veiligheidsmonitor 2024",
        "sourceUrl": "https://www.politie.be/statistieken/nl/veiligheidsmonitor/veiligheidsmonitor-2024",
        "methodologyUrl": "https://www.police.be/statistiques/sites/statspol/files/statistics_files_upload/VMS%20Archive/11_VMS%202024/VMS_2024_nl/01_Federaal/02_Tendensen/Methodologische_nota_Veiligheidsmonitor_2024.pdf",
        "sourcePdfUrls": REGION_PDFS,
        "referenceWaves": [2018, 2021, 2024],
        "provinceReferenceYear": 2024,
        "regionCount": len(regions),
        "provinceCount": len(provinces),
        "geographyNote": "Only published province and region aggregates are included. No municipality values are inferred. Local municipal tables cover a subset of participating municipalities and are not used here.",
        "methodologyNote": "Weighted row percentages from repeated cross-sectional survey waves. sampleN is the item-specific number of valid responses, not a population count. Regional trends are available for 2018, 2021 and 2024; province breakdowns are available for 2024 only. These measures describe perceived insecurity and avoidance behaviour, not police-recorded offences.",
        "licenseNote": "Publicly available Federal Police report; no separate open-data licence was identified. Cite the Federal Police and the relevant Safety Monitor 2024 regional report.",
        "manualCuration": True,
        "indicators": {
            "feelingUnsafe": {
                "label": "Voelt zich vaak of altijd onveilig",
                "definition": "Share of respondents answering 'always' or 'often' to the general feeling-of-insecurity question.",
                "tableIds": {"region": "onv A.2.6", "province": "onv A.2.10"},
            },
            "avoidPlaces": {
                "label": "Mijdt vaak of altijd bepaalde plekken in de gemeente",
                "definition": "Share of respondents answering 'always' or 'often' to avoiding certain places in their municipality.",
                "tableIds": {"region": "onv C.2.1.6", "province": "onv C.2.1.10"},
            },
        },
    },
    "regions": regions,
    "provinces": provinces,
}

output = Path(__file__).resolve().parents[1] / "src/data/generated/federal-police-safety-monitor-2024.json"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {output}: {len(regions)} regions × 3 survey waves; {len(provinces)} provinces × 2024.")
