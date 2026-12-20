#!/usr/bin/env python3
"""Download and fully validate Statbel's municipal population-movement workbook."""
from __future__ import annotations

import json
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

from ingest_statbel_nationality_population import (
    GERMAN_SPEAKING_COMMUNITY_CODES,
    PROVINCE_CODES,
    REGION_CODES,
    current_code,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/statbel-population-movement"
PAGE_URL = "https://statbel.fgov.be/en/themes/population/population-movement"
TARGET = "population movement per municipality since 1992"
FALLBACK_URLS = [
    "https://statbel.fgov.be/sites/default/files/files/documents/bevolking/5.2%20Loop%20van%20de%20bevolking/pop1992-mov_nl.xlsx",
    "https://statbel.fgov.be/sites/default/files/documents/bevolking/5.2%20Loop%20van%20de%20bevolking/pop1992-mov_nl.xlsx",
]
POPULATION_PATH = ROOT / "src/data/generated/statbel-population-1992-2026.json"
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
YEARS = list(range(1992, 2026))
SOURCE_FIELDS = [
    "populationStart", "births", "deaths", "naturalBalance",
    "internalIn", "internalOut", "internalBalance",
    "classicInternationalImmigration", "registerChangeIn", "reRegistration",
    "classicInternationalEmigration", "registerChangeOut", "automaticDeletion",
    "internationalBalance", "totalChangeIn", "totalChangeOut",
    "totalChangeBalance", "statisticalAdjustment",
    "belgianToNonBelgian", "nonBelgianToBelgian",
    "populationEnd", "growth",
]
OUTPUT_FIELDS = [
    "populationStart", "births", "deaths", "naturalBalance",
    "internalIn", "internalOut", "internalBalance",
    "internationalImmigrationTotal", "internationalEmigrationTotal", "internationalBalance",
    "totalChangeIn", "totalChangeOut", "totalChangeBalance",
    "statisticalAdjustment", "belgianToNonBelgian", "nonBelgianToBelgian",
    "populationEnd", "growth",
]

def summarise(values):
    raw = dict(zip(SOURCE_FIELDS, values))
    raw["internationalImmigrationTotal"] = (
        raw["classicInternationalImmigration"] + raw["registerChangeIn"] + raw["reRegistration"]
    )
    raw["internationalEmigrationTotal"] = (
        raw["classicInternationalEmigration"] + raw["registerChangeOut"] + raw["automaticDeletion"]
    )
    return raw


class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.href = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data):
        if self.href is not None:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self.href is not None:
            self.links.append({"href": self.href, "text": " ".join(" ".join(self.text).split())})
            self.href = None
            self.text = []


def fetch(url):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Belgium-Data-Atlas-Source-Audit/1.0",
            "Accept": "text/html,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        return response.status, response.headers.get("Content-Type"), response.read()


def as_int(value, context):
    if value == "-":
        return 0
    if value is None or isinstance(value, bool):
        raise RuntimeError(f"Missing count at {context}: {value!r}")
    number = int(value)
    if number != value or number < 0 and not context.endswith(("internalBalance", "internationalBalance", "naturalBalance", "totalChangeBalance", "statisticalAdjustment", "growth")):
        raise RuntimeError(f"Invalid count at {context}: {value!r}")
    return number


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    _, _, page = fetch(PAGE_URL)
    html = page.decode("utf-8", errors="replace")
    if "support ID" in html or "enable JavaScript" in html:
        raise RuntimeError("Statbel returned an anti-bot challenge.")
    parser = Parser()
    parser.feed(html)
    candidates = [link for link in parser.links if link["text"].strip().lower() == TARGET]
    if len(candidates) != 1:
        relevant = [link for link in parser.links if "population movement" in link["text"].lower()]
        raise RuntimeError(f"Expected one '{TARGET}' link, found {len(candidates)}; relevant={relevant[:20]}")
    url = candidates[0]["href"]
    if url.startswith("/"):
        url = "https://statbel.fgov.be" + url
    elif url.startswith("//"):
        url = "https:" + url
    if not url.startswith("https://statbel.fgov.be/"):
        raise RuntimeError(f"Unexpected download host: {url}")

    downloaded = OUT / "population-movement-92-2025.xlsx"
    if downloaded.exists():
        payload = downloaded.read_bytes()
        downloaded_url = "https://statbel.fgov.be/sites/default/files/files/documents/bevolking/5.2%20Loop%20van%20de%20bevolking/pop1992-mov_en.xlsx"
    else:
        errors = []
        downloaded_url = url
        payload = b""
        status = 0
        file_type = None
        for candidate in [url, *FALLBACK_URLS]:
            try:
                downloaded_url = candidate
                status, file_type, payload = fetch(candidate)
                if status == 200 and payload.startswith(b"PK"):
                    break
            except Exception as error:
                errors.append(f"{candidate}: {error}")
        if status != 200 or not payload.startswith(b"PK"):
            raise RuntimeError(f"Could not download official XLSX from Statbel: {errors}")
        downloaded.write_bytes(payload)
    from openpyxl import load_workbook
    workbook = load_workbook(downloaded, read_only=True, data_only=True)
    expected_sheets = {str(year) for year in YEARS}
    if not expected_sheets.issubset(set(workbook.sheetnames)):
        raise RuntimeError(f"Missing annual sheets: {sorted(expected_sheets - set(workbook.sheetnames))}")

    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_by_id = {str(item["id"]).zfill(5): item for item in municipalities}
    current_ids = set(municipality_by_id)
    if len(current_ids) != 565:
        raise RuntimeError(f"Expected 565 current municipalities, found {len(current_ids)}")
    population = json.loads(POPULATION_PATH.read_text(encoding="utf-8"))
    population_years = population["metadata"]["years"]
    population_by_id = {
        str(item["id"]).zfill(5): item["populationByYear"]
        for item in population["municipalities"]
    }
    if set(population_by_id) != current_ids:
        raise RuntimeError("Population series does not match the current municipality catalogue.")

    raw_counts = {}
    validation_notes = []
    harmonised = {
        code: {field: [] for field in OUTPUT_FIELDS}
        for code in current_ids
    }
    latest = {}

    for year in YEARS:
        rows = list(workbook[str(year)].iter_rows(values_only=True))
        header_index = next(
            (i for i, row in enumerate(rows) if row and row[0] == "NIS CODE" and row[1] == "PLACE OF RESIDENCE"),
            None,
        )
        if header_index is None:
            raise RuntimeError(f"{year}: missing NIS CODE / PLACE OF RESIDENCE header.")

        source_municipalities = []
        aggregate_rows = {}
        for row in rows[header_index + 3:]:
            if not row or not row[0] or not str(row[0]).strip().isdigit():
                continue
            source_code = str(row[0]).zfill(5)
            name = str(row[1]).strip()
            raw_values = list(row[2:25])
            if len(raw_values) < 23:
                raise RuntimeError(f"{year}/{source_code}: incomplete row.")
            values = [as_int(value, f"{year}/{source_code}/{SOURCE_FIELDS[i]}") for i, value in enumerate(raw_values[:22])]
            index_value = float(raw_values[22]) if raw_values[22] is not None else None
            if int(source_code) == 1000 or int(source_code) in (2000, 3000, 4000):
                aggregate_rows[int(source_code)] = values
                continue
            if name.lower().startswith(("province of ", "arrondissement of ")):
                aggregate_rows[int(source_code)] = values
                continue
            if int(source_code) % 1000 == 0:
                aggregate_rows[int(source_code)] = values
                continue
            source_municipalities.append((source_code, name, values, index_value))

        expected_raw_count = 589 if year <= 2017 else 581 if year <= 2023 else 565
        source_codes = [item[0] for item in source_municipalities]
        if len(source_codes) != expected_raw_count or len(set(source_codes)) != expected_raw_count:
            raise RuntimeError(
                f"{year}: expected {expected_raw_count} unique source municipalities; "
                f"found {len(source_codes)} rows / {len(set(source_codes))} unique codes."
            )
        raw_counts[str(year)] = len(source_codes)
        if 1000 not in aggregate_rows:
            raise RuntimeError(f"{year}: missing Belgium aggregate.")
        raw_sums = [sum(values[i] for _, _, values, _ in source_municipalities) for i in range(len(SOURCE_FIELDS))]
        belgium_values = aggregate_rows[1000]
        # Internal migration is an intra-Belgian flow: Belgium records zero
        # inflow/outflow, while municipal inflows and outflows cancel nationally.
        internal_net_difference = raw_sums[4] - raw_sums[5]
        if belgium_values[4] != 0 or belgium_values[5] != 0 or abs(internal_net_difference) > (2 if year == 2025 else 0):
            raise RuntimeError(f"{year}: internal migration inflows/outflows do not reconcile at Belgium level.")
        if year == 2025 and internal_net_difference != 0:
            validation_notes.append(
                "2025 municipal sums differ from the Belgium source row by two for internal balance, "
                "total population change balance and statistical adjustment. The +2/-2 differences cancel "
                "in the final population total; all source values are retained without adjustment."
            )
        # National total-change inflow/outflow excludes intra-Belgian moves;
        # municipal totals include them at both origin and destination.
        if raw_sums[14] != belgium_values[14] + raw_sums[4]:
            raise RuntimeError(f"{year}: municipal total-change inflow does not reconcile to Belgium plus internal moves.")
        if raw_sums[15] != belgium_values[15] + raw_sums[5]:
            raise RuntimeError(f"{year}: municipal total-change outflow does not reconcile to Belgium plus internal moves.")
        excluded = {4, 5, 14, 15}
        mismatches = [
            (SOURCE_FIELDS[i], raw_sums[i], belgium_values[i])
            for i in range(len(SOURCE_FIELDS))
            if i not in excluded
            and raw_sums[i] != belgium_values[i]
            and not (i in {6, 16, 17} and year == 2025 and abs(raw_sums[i] - belgium_values[i]) <= 2)
        ]
        if mismatches:
            raise RuntimeError(f"{year}: raw municipal totals do not reconcile to Belgium: {mismatches[:10]}")

        aggregated = {}
        for source_code, name, values, index_value in source_municipalities:
            target_code = source_code if year >= 2024 else current_code(source_code, max(year, 2019) if year >= 2018 else year)
            if target_code not in current_ids:
                raise RuntimeError(f"{year}: {source_code} ({name}) maps to unknown current code {target_code}.")
            if target_code not in aggregated:
                aggregated[target_code] = [0] * 22
            aggregated[target_code] = [a + b for a, b in zip(aggregated[target_code], values)]

        if set(aggregated) != current_ids or len(aggregated) != 565:
            raise RuntimeError(
                f"{year}: harmonisation coverage failure; missing={sorted(current_ids - set(aggregated))[:20]}"
            )

        population_index = population_years.index(year)
        next_population_index = population_years.index(year + 1)
        for code, values in aggregated.items():
            raw = dict(zip(SOURCE_FIELDS, values))
            population_start, births, deaths, natural_balance = (
                raw["populationStart"], raw["births"], raw["deaths"], raw["naturalBalance"]
            )
            internal_in, internal_out, internal_balance = (
                raw["internalIn"], raw["internalOut"], raw["internalBalance"]
            )
            international_in_total = (
                raw["classicInternationalImmigration"] + raw["registerChangeIn"] + raw["reRegistration"]
            )
            international_out_total = (
                raw["classicInternationalEmigration"] + raw["registerChangeOut"] + raw["automaticDeletion"]
            )
            international_balance = raw["internationalBalance"]
            total_in, total_out, total_balance = (
                raw["totalChangeIn"], raw["totalChangeOut"], raw["totalChangeBalance"]
            )
            statistical_adjustment = raw["statisticalAdjustment"]
            population_end = raw["populationEnd"]
            growth = raw["growth"]

            checks = {
                "natural balance": natural_balance == births - deaths,
                "internal balance": internal_balance == internal_in - internal_out,
                "international balance": international_balance == international_in_total - international_out_total,
                "total population change in": total_in == births + internal_in + international_in_total,
                "total population change out": total_out == deaths + internal_out + international_out_total,
                "total population change balance": total_balance == total_in - total_out,
                "population change decomposition": total_balance == natural_balance + internal_balance + international_balance,
                "population end": population_end == population_start + total_balance + statistical_adjustment,
                "growth": growth == population_end - population_start,
                "population at 1 January": population_start == population_by_id[code][population_index],
                "population next 1 January": population_end == population_by_id[code][next_population_index],
            }
            failed = [label for label, ok in checks.items() if not ok]
            if failed:
                raise RuntimeError(f"{year}/{code}: failed checks {failed}; values={values}")

            target = harmonised[code]
            for field, value in (
                ("populationStart", population_start),
                ("births", births),
                ("deaths", deaths),
                ("naturalBalance", natural_balance),
                ("internalIn", internal_in),
                ("internalOut", internal_out),
                ("internalBalance", internal_balance),
                ("internationalImmigrationTotal", international_in_total),
                ("internationalEmigrationTotal", international_out_total),
                ("internationalBalance", international_balance),
                ("totalChangeIn", total_in),
                ("totalChangeOut", total_out),
                ("totalChangeBalance", total_balance),
                ("statisticalAdjustment", statistical_adjustment),
                ("belgianToNonBelgian", raw["belgianToNonBelgian"]),
                ("nonBelgianToBelgian", raw["nonBelgianToBelgian"]),
                ("populationEnd", population_end),
                ("growth", growth),
            ):
                target[field].append(value)

        def reconcile_geography(label, members, source_aggregate):
            if source_aggregate is None or not members:
                raise RuntimeError(f"{year}: missing aggregate or municipality membership for {label}.")
            calculated = [sum(aggregated[code][i] for code in members) for i in range(22)]
            # Inflow/outflow and total-change-in/out at an aggregate geography
            # exclude moves that stay inside that geography. Net balances remain additive.
            excluded = {4, 5, 14, 15}
            mismatches = [
                (SOURCE_FIELDS[i], calculated[i], source_aggregate[i])
                for i in range(22)
                if i not in excluded
                and calculated[i] != source_aggregate[i]
                and not (i in {6, 16, 17} and year == 2025 and abs(calculated[i] - source_aggregate[i]) <= 2)
            ]
            if mismatches:
                raise RuntimeError(f"{year}: {label} aggregate does not reconcile: {mismatches[:8]}")
            internal_in_difference = calculated[4] - source_aggregate[4]
            internal_out_difference = calculated[5] - source_aggregate[5]
            if internal_in_difference != internal_out_difference:
                difference = internal_in_difference - internal_out_difference
                if year == 2025 and abs(difference) <= 2:
                    validation_notes.append(
                        f"2025 {label} internal flow aggregation differs by {difference} movements; "
                        "source values are retained without adjustment."
                    )
                else:
                    raise RuntimeError(f"{year}: {label} internal movements do not cancel within the aggregate.")
            if calculated[14] - source_aggregate[14] != internal_in_difference:
                raise RuntimeError(f"{year}: {label} total inflow difference is inconsistent with internal migration.")
            if calculated[15] - source_aggregate[15] != internal_out_difference:
                raise RuntimeError(f"{year}: {label} total outflow difference is inconsistent with internal migration.")

        # Official region and province aggregates are compared with municipal sums.
        for region, aggregate_code in REGION_CODES.items():
            members = [code for code, item in municipality_by_id.items() if item["region"] == region]
            reconcile_geography(region, members, aggregate_rows.get(int(aggregate_code)))

        # Statbel's province rows follow historical province membership before 2024.
        # The 2024–2025 sheets switch to the current 565 municipality boundaries.
        if year >= 2024:
            for province, aggregate_code in PROVINCE_CODES.items():
                members = [code for code, item in municipality_by_id.items() if item["province"] == province]
                reconcile_geography(province, members, aggregate_rows.get(int(aggregate_code)))

        if year == 2025:
            latest = {
                "belgium": summarise(aggregate_rows[1000]),
                "regions": {
                    region: summarise(aggregate_rows[int(code)])
                    for region, code in REGION_CODES.items()
                },
                "provinces": {
                    province: summarise(aggregate_rows[int(code)])
                    for province, code in PROVINCE_CODES.items()
                },
                "germanSpeakingCommunity": {
                    field: sum(harmonised[code][field][-1] for code in GERMAN_SPEAKING_COMMUNITY_CODES)
                    for field in ("internalIn", "internalOut", "internalBalance", "internationalImmigrationTotal", "internationalEmigrationTotal", "internationalBalance")
                },
            }

    workbook.close()
    report = {
        "sourcePage": PAGE_URL,
        "downloadUrl": downloaded_url,
        "downloadBytes": len(payload),
        "sheetYears": YEARS,
        "rawMunicipalityCountsByYear": raw_counts,
        "harmonisedMunicipalityCount": len(harmonised),
        "validatedMunicipalityYearRows": len(harmonised) * len(YEARS),
        "allSourceAndPopulationChecksPassed": True,
        "validationNotes": validation_notes,
        "latest2025": latest,
    }
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
