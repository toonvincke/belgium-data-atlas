#!/usr/bin/env python3
"""Import Statbel's 2025 municipal count of active VAT-registered enterprises."""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests

BASE = "https://bestat.statbel.fgov.be/bestat/"
VIEW_ID = "6eb9510f-4607-49a9-a5bf-5b9be683ed52"
PAGE_URL = urljoin(BASE, f"crosstable.xhtml?view={VIEW_ID}")
OUTPUT = Path("src/data/generated/statbel-active-vat-enterprises-2025.json")
SOURCE_URL = "https://statbel.fgov.be/en/themes/enterprises/vat-registered-businesses/vat-registered-enterprises"
LICENSE_URL = "https://statbel.fgov.be/en/cc-40"

SOURCE_ALIASES = {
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
SOURCE_REGIONS = {
    "Flanders region": "Vlaanderen",
    "Walloon region": "Wallonië",
    "Brussels-Capital region": "Brussel",
}
EXPECTED_REGIONAL_TOTALS = {
    "Vlaanderen": 755670,
    "Wallonië": 304406,
    "Brussel": 125226,
}
EXPECTED_BELGIUM_TOTAL = 1202139


def normalize_name(value: object) -> str:
    normalized = unicodedata.normalize("NFKD", str(value)).casefold()
    return "".join(character for character in normalized if character.isalnum())


def expand_municipal_hierarchy(session: requests.Session, html: str) -> str:
    view_state = None
    expanded_levels: set[int] = set()
    working_html = html

    for _ in range(4):
        matches = re.findall(
            r'<a[^>]+onclick="[^"]*PrimeFaces\.ab\(\{s:&quot;([^&]+)&quot;[^"]*?'
            r'EXPAND_ALL[^"]*?&quot;level&quot;,value:&quot;([^&]+)&quot;[^"]*?\}\);return false;"',
            working_html,
            re.I,
        )
        candidates = []
        for source_id, level in matches:
            level_match = re.search(r"TX_REFNIS_EN_LVL(\d+)", level)
            if level_match:
                candidates.append((int(level_match.group(1)), source_id, level))
        next_level = next((item for item in sorted(candidates) if item[0] not in expanded_levels), None)
        if not next_level:
            break

        level_number, source_id, level = next_level
        table_form = re.search(r'<form id="table_form1".*?</form>', working_html, re.S)
        state_match = re.search(
            r'<input[^>]+name="javax\.faces\.ViewState"[^>]+value="([^"]+)"',
            table_form.group(0) if table_form else "",
        )
        if state_match:
            view_state = state_match.group(1)
        if not view_state:
            raise RuntimeError(f"Statbel be.STAT ViewState missing before hierarchy level {level_number}")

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
        response = session.post(
            PAGE_URL,
            data=payload,
            headers={"Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest"},
            timeout=90,
        )
        response.raise_for_status()
        updated = re.search(r'<update id="crosstable"><!\[CDATA\[(.*?)\]\]></update>', response.text, re.S)
        if not updated:
            raise RuntimeError(f"Statbel be.STAT did not return the table at hierarchy level {level_number}")
        working_html = updated.group(1)
        expanded_levels.add(level_number)
        state_update = re.search(r'<update id="[^"]*ViewState[^"]*">(.*?)</update>', response.text, re.S)
        if state_update:
            view_state = state_update.group(1).replace("<![CDATA[", "").replace("]]>", "")

    if expanded_levels != {1, 2, 3}:
        raise RuntimeError(f"Municipal hierarchy expansion incomplete: {sorted(expanded_levels)}")
    return working_html


def main() -> None:
    municipality_rows = json.loads(
        Path("src/data/generated/municipalities.json").read_text(encoding="utf-8")
    )
    by_name = {item["name"]: item for item in municipality_rows}
    by_normalized_name = {normalize_name(name): item for name, item in by_name.items()}

    def resolve_municipality(source_name: object):
        normalized = normalize_name(source_name)
        if normalized in by_normalized_name:
            return by_normalized_name[normalized]
        alias = SOURCE_ALIASES.get(normalized)
        return by_name.get(alias) if alias else None

    session = requests.Session()
    session.headers.update({
        "User-Agent": "BelgiumInsight-Statbel-Importer/1.0",
        "Accept": "*/*",
    })
    page = session.get(PAGE_URL, timeout=60)
    page.raise_for_status()
    expanded_html = expand_municipal_hierarchy(session, page.text)
    metadata_response = session.get(urljoin(BASE, f"api/views/{VIEW_ID}"), timeout=60)
    metadata_response.raise_for_status()
    source_metadata = metadata_response.json()
    if not source_metadata.get("lastPublishDate"):
        raise RuntimeError("Statbel be.STAT did not expose a source publication timestamp")
    source_updated_at = datetime.fromtimestamp(
        source_metadata["lastPublishDate"] / 1000, tz=timezone.utc
    ).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    table = pd.read_html(StringIO(expanded_html), thousands=".", decimal=",")[0]

    total_rows = table[
        table.iloc[:, 0].astype(str).eq("All economic activities")
        & table.iloc[:, 1].astype(str).eq("All economic activities")
    ]
    if total_rows.empty:
        raise RuntimeError("The Statbel table does not contain its all-activities total row")
    total_row = total_rows.iloc[-1]

    values: dict[str, int] = {}
    source_region_for_id: dict[str, str] = {}
    for index, column in enumerate(table.columns):
        if len(column) <= 6:
            continue
        municipality = resolve_municipality(column[6])
        if municipality is None:
            continue
        source_region = str(column[3])
        if source_region not in SOURCE_REGIONS:
            raise ValueError(f"Unexpected source region for {municipality['name']}: {source_region}")
        raw_value = total_row.iloc[index]
        if pd.isna(raw_value) or str(raw_value).strip() == ".":
            raise ValueError(f"Missing total for municipality {municipality['name']}")
        value = int(raw_value)
        if value < 0:
            raise ValueError(f"Negative enterprise count for {municipality['name']}")
        municipality_id = municipality["id"]
        if municipality_id in values:
            raise ValueError(f"Duplicate municipality in Statbel table: {municipality_id}")
        values[municipality_id] = value
        source_region_for_id[municipality_id] = SOURCE_REGIONS[source_region]

    expected_ids = {item["id"] for item in municipality_rows}
    if set(values) != expected_ids:
        missing = sorted(expected_ids - set(values))
        extra = sorted(set(values) - expected_ids)
        raise ValueError(f"Municipality coverage mismatch; missing={missing}, extra={extra}")

    regional_totals: dict[str, int] = {}
    for source_region, region_name in SOURCE_REGIONS.items():
        matching_columns = [
            index for index, column in enumerate(table.columns)
            if len(column) > 6
            and column[3] == source_region
            and column[4] == source_region
            and column[5] == source_region
            and column[6] == source_region
        ]
        if len(matching_columns) != 1:
            raise ValueError(f"Expected one published total for {region_name}, got {len(matching_columns)}")
        regional_totals[region_name] = int(total_row.iloc[matching_columns[0]])
        municipal_sum = sum(value for code, value in values.items() if source_region_for_id[code] == region_name)
        if municipal_sum != regional_totals[region_name]:
            raise ValueError(f"Municipal sum does not reconcile for {region_name}: {municipal_sum} != {regional_totals[region_name]}")
        if regional_totals[region_name] != EXPECTED_REGIONAL_TOTALS[region_name]:
            raise ValueError(f"Published regional reference changed for {region_name}: {regional_totals[region_name]}")

    national_columns = [
        index for index, column in enumerate(table.columns)
        if len(column) > 6 and all(str(value) == "All localities" for value in column[2:7])
    ]
    if len(national_columns) != 1:
        raise ValueError(f"Expected one Belgium total, got {len(national_columns)}")
    national_total = int(total_row.iloc[national_columns[0]])
    if national_total != EXPECTED_BELGIUM_TOTAL:
        raise ValueError(f"Published Belgium reference changed: {national_total}")

    payload = {
        "metadata": {
            "year": 2025,
            "referenceDate": "2025-12-31",
            "sourceUpdatedAt": source_updated_at,
            "retrievedAt": datetime.now(timezone.utc).isoformat(),
            "dataUnit": "Actieve btw-plichtige ondernemingen (btw-eenheden)",
            "definition": "Aantal actieve btw-plichtige ondernemingen op 31 december 2025, naar locatie van de hoofdzetel en NACE-BEL 2025.",
            "geographyNote": "De gemeentelijke indeling volgt de locatie van de hoofdzetel. Dit zijn geen vestigingseenheden, filialen of werklocaties. Buitenlandse en onbekende locaties zijn afzonderlijke broncategorieën en worden niet aan Belgische gemeenten toegewezen.",
            "classificationNote": "De bron gebruikt NACE-BEL 2025. Dit is een momentopname voor 2025 en geen jaarlijkse tijdreeks.",
            "license": "Creative Commons Naamsvermelding 4.0 Internationaal (CC BY 4.0)",
            "licenseUrl": LICENSE_URL,
            "sourceUrl": SOURCE_URL,
            "tableUrl": PAGE_URL,
            "viewId": VIEW_ID,
        },
        "aggregates": {
            "belgium": national_total,
            "municipalAndRegionalCoverageTotal": sum(regional_totals.values()),
            "outsideMunicipalAndRegionalCoverage": national_total - sum(regional_totals.values()),
            "regions": regional_totals,
        },
        "values": dict(sorted(values.items())),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Imported {len(values)} municipalities; regional and Belgium source checks passed.")


if __name__ == "__main__":
    main()
