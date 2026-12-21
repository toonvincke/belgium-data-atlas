#!/usr/bin/env python3
"""Read-only probe of official Statbel be.STAT enterprise and bankruptcy views."""
from __future__ import annotations

import json
import re
import csv
import unicodedata
from io import StringIO
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

import requests
import pandas as pd

BASE = "https://bestat.statbel.fgov.be/bestat/"
VIEWS = {
    "vat_active_2025": "6eb9510f-4607-49a9-a5bf-5b9be683ed52",
    "bankruptcies_monthly": "36413eae-d40f-428d-9e7b-dac64f38a39e",
    "bankruptcies_historical": "f00cf502-ee2f-48a8-8b1a-0b323f02350b",
}
OUT = Path("statbel-enterprise-probe")
OUT.mkdir(exist_ok=True)
session = requests.Session()
session.headers.update({"User-Agent": "BelgiumInsight-Statbel-source-probe/1.0", "Accept": "*/*"})


class FormParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form":
            self.current = {"attrs": attrs, "selects": [], "inputs": []}
            self.forms.append(self.current)
        elif self.current is not None and tag == "select":
            self.current["selects"].append({"name": attrs.get("name"), "id": attrs.get("id"), "options": []})
        elif self.current is not None and tag == "option" and self.current["selects"]:
            self.current["selects"][-1]["options"].append({"value": attrs.get("value"), "selected": "selected" in attrs})
        elif self.current is not None and tag == "input":
            self.current["inputs"].append({k: attrs.get(k) for k in ("name", "id", "type", "value")})

    def handle_endtag(self, tag):
        if tag == "form":
            self.current = None


def save_response(path: Path, response: requests.Response, max_bytes: int = 20_000_000):
    data = response.content[:max_bytes]
    path.write_bytes(data)
    return {
        "status": response.status_code,
        "url": response.url,
        "content_type": response.headers.get("content-type"),
        "content_length": response.headers.get("content-length"),
        "bytes_saved": len(data),
        "truncated": len(response.content) > max_bytes,
        "preview": data[:500].decode("utf-8", errors="replace"),
    }


report = {"publisher": "Statbel be.STAT", "views": {}}
for key, view_id in VIEWS.items():
    page = None
    record = {"view_id": view_id, "requests": {}}
    page_url = urljoin(BASE, f"crosstable.xhtml?view={view_id}")
    try:
        page = session.get(page_url, timeout=60)
        record["requests"]["page"] = save_response(OUT / f"{key}-page.html", page)
        parser = FormParser()
        parser.feed(page.text)
        record["forms"] = parser.forms
        record["page_export_links"] = sorted(set(
            urljoin(page.url, href)
            for href in re.findall(r'''href=["']([^"']*(?:csv|xlsx|xls|json|export)[^"']*)["']''', page.text, re.I)
        ))
    except Exception as exc:
        record["requests"]["page_error"] = repr(exc)

    # The standard views render Region by default. Try the be.STAT hierarchy's
    # expand-all action to descend through provinces to municipalities.
    working_html = page.text if page is not None else ""
    view_state = None
    expanded_geo_levels = set()
    for depth in range(4):
        if not working_html:
            break
        matches = re.findall(
            r'<a[^>]+onclick="[^"]*PrimeFaces\.ab\(\{s:&quot;([^&]+)&quot;[^"]*?'
            r'EXPAND_ALL[^"]*?&quot;level&quot;,value:&quot;([^&]+)&quot;[^"]*?\}\);return false;"',
            working_html,
            re.I,
        )
        geo_matches = []
        for source_id, level in matches:
            level_match = re.search(r'TX_REFNIS_EN_LVL(\d+)', level)
            if level_match:
                geo_matches.append((int(level_match.group(1)), source_id, level))
        next_level = next((item for item in sorted(geo_matches) if item[0] not in expanded_geo_levels), None)
        if not next_level:
            break
        level_number, source_id, level = next_level
        table_match = re.search(r'<form id="table_form1".*?</form>', working_html, re.S)
        state_match = re.search(
            r'<input[^>]+name="javax\.faces\.ViewState"[^>]+value="([^"]+)"',
            table_match.group(0) if table_match else "",
        )
        if state_match:
            view_state = state_match.group(1)
        if not view_state:
            record.setdefault("expansion", []).append({"level": level, "error": "table view-state not found"})
            break
        payload = {
            "javax.faces.partial.ajax": "true",
            "javax.faces.source": source_id,
            "javax.faces.partial.execute": "table_form1",
            "javax.faces.partial.render": "navigation-form crosstable viewInfoLabel sidemenu-form:sidemenu-form-tab:clearForm",
            source_id: source_id,
            "actionType": "NAVIGATE",
            "action": "EXPAND_ALL",
            "level": level,
            "table_form1_SUBMIT": "1",
            "javax.faces.ViewState": view_state,
        }
        try:
            ajax = session.post(
                page_url,
                data=payload,
                headers={"Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest"},
                timeout=90,
            )
            (OUT / f"{key}-ajax-response-{depth + 1}.xml").write_text(ajax.text, encoding="utf-8")
            expansion = {
                "level": level,
                "status": ajax.status_code,
                "content_type": ajax.headers.get("content-type"),
                "preview": ajax.text[:1200],
            }
            record.setdefault("expansion", []).append(expansion)
            if ajax.status_code != 200:
                break
            updated = re.search(r'<update id="crosstable"><!\[CDATA\[(.*?)\]\]></update>', ajax.text, re.S)
            if not updated:
                expansion["error"] = "No crosstable update returned"
                break
            working_html = updated.group(1)
            expanded_geo_levels.add(level_number)
            state_update = re.search(r'<update id="[^"]*ViewState[^"]*">(.*?)</update>', ajax.text, re.S)
            if state_update:
                view_state = state_update.group(1).replace("<![CDATA[", "").replace("]]>", "")
            (OUT / f"{key}-expanded-{depth + 1}.html").write_text(working_html, encoding="utf-8")
        except Exception as exc:
            record.setdefault("expansion", []).append({"level": level, "error": repr(exc)})
            break
    record["expanded_geographic_levels"] = sorted(expanded_geo_levels)

    endpoints = {
        "view_metadata": f"api/views/{view_id}",
        "csv": f"api/views/{view_id}/result/CSV",
        "json": f"api/views/{view_id}/result/JSON",
        "xlsx": f"api/views/{view_id}/result/XLSX",
        "pdf": f"api/views/{view_id}/result/PDF",
    }
    for label, endpoint in endpoints.items():
        try:
            response = session.get(urljoin(BASE, endpoint), timeout=90)
            record["requests"][label] = save_response(OUT / f"{key}-{label}.bin", response)
        except Exception as exc:
            record["requests"][label + "_error"] = repr(exc)
    # Convert the fully expanded municipal table into a temporary, auditable
    # CSV and reconcile it to the publisher's standard regional CSV export.
    try:
        municipalities = json.loads(Path("src/data/generated/municipalities.json").read_text(encoding="utf-8"))
        by_name = {item["name"]: item for item in municipalities}
        source_aliases = {
            "brussels": "Brussel / Bruxelles",
            "auderghem": "Oudergem / Auderghem",
            "berchemsainteagathe": "Sint-Agatha-Berchem / Berchem-Sainte-Agathe",
            "forest": "Vorst / Forest",
            "ixelles": "Elsene / Ixelles",
            "molenbeeksaintjean": "Sint-Jans-Molenbeek / Molenbeek-Saint-Jean",
            "saintgilles": "Sint-Gillis / Saint-Gilles",
            "saintjossetennoode": "Sint-Joost-ten-Node / Saint-Josse-ten-Noode",
            "schaerbeek": "Schaarbeek / Schaerbeek",
            "uccle": "Ukkel / Uccle",
            "watermaelboitsfort": "Watermaal-Bosvoorde / Watermael-Boitsfort",
            "weismes": "Waimes",
            "woluwesaintlambert": "Sint-Lambrechts-Woluwe / Woluwe-Saint-Lambert",
            "woluwesaintpierre": "Sint-Pieters-Woluwe / Woluwe-Saint-Pierre",
        }
        def normalize_name(value):
            normalized = unicodedata.normalize("NFKD", str(value)).casefold()
            return "".join(character for character in normalized if character.isalnum())
        by_normalized_name = {normalize_name(name): item for name, item in by_name.items()}
        def resolve_municipality(source_name):
            normalized = normalize_name(source_name)
            if normalized in by_normalized_name:
                return by_normalized_name[normalized]
            canonical_name = source_aliases.get(normalized)
            return by_name.get(canonical_name) if canonical_name else None
        region_names = {
            "Flanders region": "Vlaanderen",
            "Walloon region": "Wallonië",
            "Brussels-Capital region": "Brussel",
        }
        table = pd.read_html(StringIO(working_html), thousands=".", decimal=",")[0]
        if key == "vat_active_2025":
            municipal_columns = [
                (index, column) for index, column in enumerate(table.columns)
                if len(column) > 6 and resolve_municipality(column[6]) is not None
            ]
            total_mask = (
                table.iloc[:, 0].astype(str).eq("All economic activities")
                & table.iloc[:, 1].astype(str).eq("All economic activities")
            )
            total_rows = table[total_mask]
            total_row = total_rows.iloc[-1] if not total_rows.empty else table.iloc[-1]
            municipal_values = []
            for index, column in municipal_columns:
                municipality = resolve_municipality(column[6])
                raw_value = total_row.iloc[index]
                value = None if pd.isna(raw_value) else int(raw_value)
                municipal_values.append({
                    "nis_code": municipality["id"],
                    "municipality": municipality["name"],
                    "region": municipality["region"],
                    "source_region": str(column[3]),
                    "active_vat_enterprises_2025": value,
                })
            pd.DataFrame(municipal_values).to_csv(OUT / f"{key}-municipal.csv", index=False)
            regional_checks = []
            for source_region, app_region in region_names.items():
                direct = [
                    index for index, column in enumerate(table.columns)
                    if len(column) > 6 and column[3] == source_region
                    and column[4] == source_region and column[5] == source_region
                    and column[6] == source_region
                ]
                published = int(total_row.iloc[direct[0]]) if direct else None
                municipal_sum = sum(
                    row["active_vat_enterprises_2025"] or 0
                    for row in municipal_values if row["source_region"] == source_region
                )
                regional_checks.append({
                    "region": app_region,
                    "published_regional_total": published,
                    "sum_of_municipalities_present": municipal_sum,
                    "difference": None if published is None else published - municipal_sum,
                })
            source_names = {row["municipality"] for row in municipal_values}
            record["municipal_validation"] = {
                "table_shape": list(table.shape),
                "municipality_rows": len(municipal_values),
                "unique_municipalities": len(source_names),
                "missing_municipalities": sorted(set(by_name) - source_names),
                "regional_reconciliation": regional_checks,
                "note": "The source table is based on location of head office; missing municipality values are not imputed.",
            }
        else:
            name_column = table.iloc[:, 4].astype(str)
            municipality_rows = table[name_column.map(lambda value: resolve_municipality(value) is not None)].copy()
            period_columns = list(range(6, len(table.columns)))
            output_rows = []
            for _, row in municipality_rows.iterrows():
                municipality = resolve_municipality(row.iloc[4])
                for index in period_columns:
                    raw_value = row.iloc[index]
                    is_dot = str(raw_value).strip() == "."
                    value = 0 if is_dot else (None if pd.isna(raw_value) else int(raw_value))
                    output_rows.append({
                        "nis_code": municipality["id"],
                        "municipality": municipality["name"],
                        "region": municipality["region"],
                        "source_region": str(row.iloc[1]),
                        "province": str(row.iloc[2]),
                        "district": str(row.iloc[3]),
                        "period": str(table.columns[index][-1]),
                        "bankruptcies": value,
                        "source_cell_was_dot": is_dot,
                    })
            pd.DataFrame(output_rows).to_csv(OUT / f"{key}-municipal.csv", index=False)
            with (OUT / f"{key}-csv.bin").open(encoding="utf-8", newline="") as source_file:
                source_rows = list(csv.DictReader(source_file))
            regional_checks = []
            for source_region, app_region in region_names.items():
                for index in period_columns:
                    period = str(table.columns[index][-1])
                    municipal_sum = sum(
                        row["bankruptcies"] or 0 for row in output_rows
                        if row["source_region"] == source_region and row["period"] == period
                    )
                    if key == "bankruptcies_monthly":
                        published_rows = [
                            item for item in source_rows
                            if item.get("Region") == source_region and item.get("Month") == period
                        ]
                    else:
                        published_rows = [
                            item for item in source_rows
                            if item.get("Region") == source_region and item.get("Year") == period
                        ]
                    total_field = "Number of bankruptcies"
                    published = int(published_rows[0][total_field]) if published_rows else None
                    regional_checks.append({
                        "region": app_region,
                        "period": period,
                        "published_regional_total": published,
                        "sum_of_municipalities_present": municipal_sum,
                        "difference": None if published is None else published - municipal_sum,
                    })
            source_names = {resolve_municipality(value)["name"] for value in municipality_rows.iloc[:, 4].tolist()}
            record["municipal_validation"] = {
                "table_shape": list(table.shape),
                "municipality_rows": int(len(municipality_rows)),
                "unique_municipalities": len(source_names),
                "missing_municipalities": sorted(set(by_name) - source_names),
                "period_count": len(period_columns),
                "dot_cells_treated_as_zero_for_reconciliation": sum(bool(row["source_cell_was_dot"]) for row in output_rows),
                "regional_reconciliation_mismatch_count": sum(
                    1 for check in regional_checks if check["difference"] not in (0, None)
                ),
                "regional_reconciliation": regional_checks,
                "note": "Dot cells are provisionally treated as zero only for count-total reconciliation; preserve the source marker in the CSV. A municipality absent as a source row remains missing even if regional totals reconcile.",
            }
    except Exception as exc:
        record["municipal_validation_error"] = repr(exc)
    report["views"][key] = record

(OUT / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({
    key: {
        "expansion": rec.get("expansion", []),
        "requests": {
            name: {k: v for k, v in value.items() if k != "preview"} if isinstance(value, dict) else value
            for name, value in rec["requests"].items()
        },
    }
    for key, rec in report["views"].items()
}, indent=2, ensure_ascii=False))
