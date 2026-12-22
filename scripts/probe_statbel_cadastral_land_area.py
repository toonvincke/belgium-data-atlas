#!/usr/bin/env python3
"""Read-only validation of Statbel's municipal cadastral land-area workbook and be.STAT view."""
from __future__ import annotations

import json
import re
import unicodedata
from io import BytesIO, StringIO
from pathlib import Path

import pandas as pd
import requests
from openpyxl import load_workbook

VIEW_ID = "a9d38c56-1d35-4d18-b1cc-00a43b17dfe7"
REGIONAL_VIEW_ID = "98d704f1-0a0a-40ee-8945-dd5453eddd7c"
BASE = "https://bestat.statbel.fgov.be/bestat"
WORKBOOK_URL = (
    "https://statbel.fgov.be/sites/default/files/files/documents/"
    "Bouwen%20%26%20wonen/2.6%20Bodembezetting%20volgens%20het%20Kadasterregister/"
    "Bodembezetting%20volgens%20het%20Kadaster%20opp%20per%20gemeente.xlsx"
)
OUT = Path("statbel-cadastral-land-area-probe")
OUT.mkdir(exist_ok=True)
session = requests.Session()
session.headers.update({
    "User-Agent": "BelgiumInsight-Statbel-Cadastral-Area-Probe/1.0",
    "Accept": "text/html,application/json,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
})

def save_response(path: Path, response: requests.Response):
    path.write_bytes(response.content)
    return {
        "status": response.status_code,
        "url": response.url,
        "content_type": response.headers.get("content-type"),
        "bytes": len(response.content),
        "preview": response.text[:800] if "text" in response.headers.get("content-type", "") or "json" in response.headers.get("content-type", "") else None,
    }

report = {
    "publisher": "Statbel / FPS Finance (AAPD cadastral administrative data)",
    "municipal_view_id": VIEW_ID,
    "regional_view_id": REGIONAL_VIEW_ID,
    "municipal_view_url": f"{BASE}/crosstable.xhtml?view={VIEW_ID}",
    "municipal_csv_url": f"{BASE}/api/views/{VIEW_ID}/result/CSV",
    "municipal_json_url": f"{BASE}/api/views/{VIEW_ID}/result/JSON",
    "regional_view_url": f"{BASE}/crosstable.xhtml?view={REGIONAL_VIEW_ID}",
    "regional_csv_url": f"{BASE}/api/views/{REGIONAL_VIEW_ID}/result/CSV",
    "workbook_url": WORKBOOK_URL,
    "methodological_warnings": [
        "Total administrative area through 2017 is based on the historical cadastral register; from 2018 onward it is based on CADGIS.",
        "From 2018, the coastal strip between the sea wall and low-water line is included in non-cadastral area for ten coastal municipalities.",
        "Cadastral area is not the same as built-up area; preserve the detailed cadastral categories and units.",
        "Do not mix the separate cadastral-income workbook with the land-area workbook.",
        "The official municipal total area is rounded to hectares; effective measured area may be available in centiares.",
    ],
}
urls = {
    "municipal_page": report["municipal_view_url"],
    "municipal_metadata": f"{BASE}/api/views/{VIEW_ID}",
    "municipal_csv": report["municipal_csv_url"],
    "municipal_json": report["municipal_json_url"],
    "regional_csv": report["regional_csv_url"],
    "workbook": WORKBOOK_URL,
}
responses = {}
for key, url in urls.items():
    try:
        response = session.get(url, timeout=120)
        ext = {"municipal_page": "html", "municipal_metadata": "json", "municipal_csv": "csv", "municipal_json": "json", "regional_csv": "csv", "workbook": "xlsx"}[key]
        responses[key] = save_response(OUT / f"{key}.{ext}", response)
        if response.status_code != 200:
            report.setdefault("errors", []).append(f"{key}: HTTP {response.status_code}")
    except Exception as exc:
        responses[key] = {"error": repr(exc)}
report["responses"] = responses

municipalities = json.loads(Path("src/data/generated/municipalities.json").read_text(encoding="utf-8"))
current_codes = {str(item["id"]).zfill(5) for item in municipalities}
municipality_meta = {
    str(item["id"]).zfill(5): {
        "province": norm(item.get("province")),
        "region": {
            "vlaanderen": "Vlaams Gewest",
            "wallonie": "Waals Gewest",
            "brussel": "Brussels Hoofdstedelijk Gewest",
        }.get(norm(item.get("region"))),
    }
    for item in municipalities
}
report["reference_municipality_count"] = len(current_codes)

def norm(value):
    text = unicodedata.normalize("NFKD", str(value)).casefold()
    return "".join(ch for ch in text if ch.isalnum())

try:
    path = OUT / "workbook.xlsx"
    if path.exists() and path.stat().st_size > 1000:
        wb = load_workbook(path, read_only=True, data_only=True)
        report["workbook"] = {"sheet_names": wb.sheetnames, "sheets": []}
        for ws in wb.worksheets:
            preview_rows = list(ws.iter_rows(min_row=1, max_row=min(ws.max_row or 20, 20), values_only=True))
            header_candidates = []
            for row_index, row in enumerate(preview_rows, start=1):
                headers = [str(v).strip() if v is not None else "" for v in row]
                lowered = [h.casefold() for h in headers]
                if any(term in " ".join(lowered) for term in ("refnis", "nis-code", "nis code", "code nis", "gemeente")):
                    header_candidates.append({"row": row_index, "headers": headers})
            sheet_report = {
                "name": ws.title,
                "max_row": ws.max_row,
                "max_column": ws.max_column,
                "header_candidates": header_candidates[:8],
                "preview": [[str(v) if v is not None else None for v in row] for row in preview_rows[:12]],
            }
            report["workbook"]["sheets"].append(sheet_report)
            # Inspect each sheet for a 5-digit municipality code column.
            header_row = 2
            headers = [str(v).strip().casefold() if v is not None else "" for v in preview_rows[header_row - 1]]
            code_index = next((i for i, h in enumerate(headers) if h in ("refnis", "nis-code", "nis code", "code nis", "nis")), None)
            if code_index is not None:
                year_row = next(ws.iter_rows(min_row=1, max_row=1, values_only=True))
                year_columns = [(i, int(value)) for i, value in enumerate(year_row) if isinstance(value, (int, float)) and 1900 <= value <= 2100]
                years = [year for _, year in year_columns]
                category_labels = {}
                category_counts = {}
                code_counts = {}
                code_categories = {}
                municipal_2026 = {}
                region_sums = {}
                province_sums = {}
                data_row_count = 0
                for data_row in ws.iter_rows(min_row=header_row + 1, values_only=True):
                    value = data_row[code_index] if len(data_row) > code_index else None
                    if value is None:
                        continue
                    raw = str(int(value)) if isinstance(value, float) and value.is_integer() else str(value).strip()
                    raw = raw[:-2] if raw.endswith(".0") else raw
                    if not raw.isdigit() or len(raw) > 5:
                        continue
                    code = raw.zfill(5)
                    category = str(data_row[2]).strip()
                    category_labels[category] = str(data_row[3]).strip()
                    category_counts[category] = category_counts.get(category, 0) + 1
                    code_counts[code] = code_counts.get(code, 0) + 1
                    code_categories.setdefault(code, set()).add(category)
                    data_row_count += 1
                    region = municipality_meta.get(code, {}).get("region")
                    province = municipality_meta.get(code, {}).get("province")
                    for year_column, year in year_columns:
                        if year != 2026:
                            continue
                        total_area = data_row[year_column + 3] if len(data_row) > year_column + 3 else None
                        if isinstance(total_area, (int, float)):
                            if region:
                                key = (region, category)
                                region_sums[key] = region_sums.get(key, 0.0) + float(total_area)
                            if province:
                                key = (province, category)
                                province_sums[key] = province_sums.get(key, 0.0) + float(total_area)
                            municipal_2026.setdefault(code, {})[category] = float(total_area)
                        else:
                            municipal_2026.setdefault(code, {})[category] = None

                duplicates = sorted(code for code, count in code_counts.items() if count != 31)
                sheet_report["code_validation"] = {
                    "header_row": header_row,
                    "code_column": headers[code_index],
                    "data_rows": data_row_count,
                    "unique_codes": len(code_counts),
                    "matched_current_municipalities": len(set(code_counts) & current_codes),
                    "missing_current_codes": sorted(current_codes - set(code_counts)),
                    "unexpected_codes": sorted(set(code_counts) - current_codes),
                    "rows_per_municipality_other_than_31": duplicates,
                    "categories": category_labels,
                    "category_row_counts": category_counts,
                    "years": years,
                    "missing_years_within_span": sorted(set(range(min(years), max(years) + 1)) - set(years)),
                    "latest_year": max(years),
                    "methodology_break": "Total administrative area through 2017 is based on the historical cadastral register; from 2018 onward it is based on CADGIS.",
                }

                # Validate nested category arithmetic for every municipality in 2026.
                unbuilt_children = ("1AE", "1BC", "1DI", "1F", "1G", "1H", "1J", "1K", "1L", "1MNOP")
                built_children = ("2A1A2", "2B", "2C", "2DEF", "2G", "2H", "2I", "2JK", "2L", "2M", "2N", "2O", "2P", "2Q", "2RST")
                arithmetic_failures = []
                for code, values in municipal_2026.items():
                    def total(key):
                        value = values.get(key)
                        return float(value) if isinstance(value, (int, float)) else 0.0
                    checks = (
                        ("unbuilt_subcategories", total("1TOT"), sum(total(key) for key in unbuilt_children)),
                        ("built_subcategories", total("2TOT"), sum(total(key) for key in built_children)),
                        ("cadastral_area", total("4TOT"), total("1TOT") + total("2TOT")),
                        ("total_area", total("6TOT"), total("4TOT") + total("5TOT")),
                    )
                    for name, actual, expected in checks:
                        if abs(actual - expected) > 0.001:
                            arithmetic_failures.append({"municipality": code, "check": name, "actual": actual, "expected": expected})
                sheet_report["municipal_2026_arithmetic"] = {
                    "municipalities_checked": len(municipal_2026),
                    "failures_over_0_001_ha": arithmetic_failures[:30],
                    "failure_count": len(arithmetic_failures),
                }

                # Compare the municipal sums with the official be.STAT province and region aggregates.
                def category_code(label):
                    match = re.search(r"\\(([0-9A-Z]+)\\)", str(label))
                    return match.group(1) if match else None
                municipal_csv_path = OUT / "municipal_csv.csv"
                regional_csv_path = OUT / "regional_csv.csv"
                reconciliations = []
                if municipal_csv_path.exists():
                    province_frame = pd.read_csv(municipal_csv_path)
                    for _, source_row in province_frame.iterrows():
                        category = category_code(source_row["Rubrieken niveau 1"])
                        province_label = norm(str(source_row["Provincie"]).replace("Provincie", "").strip())
                        if not category or not province_label or pd.isna(source_row["Totale oppervlakte"]):
                            continue
                        published = float(source_row["Totale oppervlakte"])
                        calculated = province_sums.get((province_label, category))
                        reconciliations.append({
                            "level": "province",
                            "geography": source_row["Provincie"],
                            "category": category,
                            "published_ha": published,
                            "municipal_sum_ha": calculated,
                            "difference_ha": None if calculated is None else calculated - published,
                        })
                if regional_csv_path.exists():
                    region_frame = pd.read_csv(regional_csv_path)
                    for _, source_row in region_frame.iterrows():
                        category = category_code(source_row["Rubrieken niveau 1"])
                        if not category or pd.isna(source_row["Totale oppervlakte"]):
                            continue
                        published = float(source_row["Totale oppervlakte"])
                        calculated = region_sums.get((source_row["Gewest"], category))
                        reconciliations.append({
                            "level": "region",
                            "geography": source_row["Gewest"],
                            "category": category,
                            "published_ha": published,
                            "municipal_sum_ha": calculated,
                            "difference_ha": None if calculated is None else calculated - published,
                        })
                sheet_report["municipal_aggregate_reconciliation_2026"] = {
                    "comparisons": reconciliations,
                    "comparison_count": len(reconciliations),
                    "max_absolute_difference_ha": max((abs(item["difference_ha"]) for item in reconciliations if item["difference_ha"] is not None), default=None),
                    "differences_over_0_001_ha": [item for item in reconciliations if item["difference_ha"] is not None and abs(item["difference_ha"]) > 0.001],
                }
        wb.close()
except Exception as exc:
    report.setdefault("errors", []).append(f"Workbook inspection: {exc!r}")

for key in ("municipal_csv", "regional_csv"):
    try:
        path = OUT / f"{key}.csv"
        if path.exists() and path.stat().st_size:
            frame = pd.read_csv(path, sep=None, engine="python")
            report.setdefault("csv_inspection", {})[key] = {
                "shape": list(frame.shape),
                "columns": [str(c) for c in frame.columns],
                "sample": frame.head(15).fillna("").astype(str).values.tolist(),
                "unique_years": sorted(frame["Jaar"].dropna().astype(str).unique().tolist()) if "Jaar" in frame.columns else None,
                "unique_categories": sorted(frame["Rubrieken niveau 1"].dropna().astype(str).unique().tolist()) if "Rubrieken niveau 1" in frame.columns else None,
            }
    except Exception as exc:
        report.setdefault("errors", []).append(f"{key} parsing: {exc!r}")

(OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
print(json.dumps({
    "responses": {key: value.get("status", value.get("error")) for key, value in responses.items()},
    "reference_municipalities": len(current_codes),
    "workbook": report.get("workbook", {}).get("sheet_names"),
    "csv_inspection": report.get("csv_inspection"),
    "errors": report.get("errors", []),
    "artifact": str(OUT),
}, ensure_ascii=False, indent=2, default=str))
