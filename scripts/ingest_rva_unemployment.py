#!/usr/bin/env python3
"""Download and normalize RVA municipal full-unemployment annual averages."""
from __future__ import annotations

import json
import re
import unicodedata
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import xlrd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
MUNICIPALITIES_PATH = ROOT / "src/data/generated/municipalities.json"
OUTPUT_PATH = ROOT / "src/data/generated/rva-unemployment-2017-2026.json"
RVA_URL = "https://www.rva.be/sites/default/files/assets/statistiques/113/CCI_Commune_Statut_UP_NL.xls"
REFNIS_URL = "https://statbel.fgov.be/sites/default/files/files/opendata/REFNIS%20code/TU_COM_REFNIS-20250101.xlsx"
RVA_PAGE = "https://www.rva.be/statistieken/maandelijkse-cijfers/cijfers-volgens-statuut-gemeente-arrondissement-en-provincie"
YEARS = list(range(2017, 2027))


def normalize_name(value: Any) -> str:
    text = str(value).strip().lower()
    text = text.replace("ü", "ue").replace("ö", "oe").replace("ä", "ae").replace("ß", "ss")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def parse_average(value: Any) -> tuple[float | None, bool]:
    if value is None or value == "":
        return None, False
    if isinstance(value, str) and "<10" in value:
        return None, True
    if isinstance(value, (int, float)):
        number = float(value)
        if number < 0:
            raise ValueError(f"Negative RVA value: {number}")
        return round(number, 1), False
    try:
        number = float(str(value).replace(",", ".").strip())
    except (TypeError, ValueError):
        return None, False
    if number < 0:
        raise ValueError(f"Negative RVA value: {number}")
    return round(number, 1), False


def download(url: str, target: Path) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "BelgiumInsight-data-ingestion/1.0"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        if response.status != 200:
            raise SystemExit(f"Download returned HTTP {response.status}: {url}")
        payload = response.read()
    target.write_bytes(payload)
    return payload


def main() -> None:
    municipalities = json.loads(MUNICIPALITIES_PATH.read_text(encoding="utf-8"))
    municipality_by_id = {str(m["id"]).zfill(5): m for m in municipalities}
    current_codes = set(municipality_by_id)
    if len(current_codes) != 565:
        raise SystemExit(f"Expected 565 current municipalities, found {len(current_codes)}")

    temp_dir = ROOT / ".rva-import"
    temp_dir.mkdir(exist_ok=True)
    rva_path = temp_dir / "CCI_Commune_Statut_UP_NL.xls"
    refnis_path = temp_dir / "TU_COM_REFNIS-20250101.xlsx"
    rva_bytes = download(RVA_URL, rva_path)
    refnis_bytes = download(REFNIS_URL, refnis_path)
    if len(rva_bytes) < 10_000 or len(refnis_bytes) < 10_000:
        raise SystemExit("One of the downloaded official workbooks is unexpectedly small")

    ref_wb = load_workbook(refnis_path, read_only=True, data_only=True)
    ref_sheet = ref_wb["TU_COM_REFNIS"]
    alias_candidates: dict[str, set[str]] = {}

    # Prefer the Dutch and German names used in the Dutch RVA workbook.
    for row in ref_sheet.iter_rows(min_row=2, values_only=True):
        level, code, _parent, german, _french, dutch, _start, end = row[:8]
        code = str(code).zfill(5)
        if str(level) != "4" or code not in current_codes or "9999" not in str(end):
            continue
        for name in (dutch, german):
            if not name:
                continue
            variants = [str(name).strip()]
            if " (" in str(name):
                variants.append(str(name).split(" (", 1)[0].strip())
            for variant in variants:
                key = normalize_name(variant)
                alias_candidates.setdefault(key, set()).add(code)

    # Add French aliases only when they do not conflict with Dutch/German aliases.
    for row in ref_sheet.iter_rows(min_row=2, values_only=True):
        level, code, _parent, _german, french, _dutch, _start, end = row[:8]
        code = str(code).zfill(5)
        if str(level) != "4" or code not in current_codes or "9999" not in str(end) or not french:
            continue
        variants = [str(french).strip()]
        if " (" in str(french):
            variants.append(str(french).split(" (", 1)[0].strip())
        for variant in variants:
            key = normalize_name(variant)
            if key not in alias_candidates:
                alias_candidates[key] = {code}
            elif alias_candidates[key] == {code}:
                continue

    aliases = {name: next(iter(codes)) for name, codes in alias_candidates.items() if len(codes) == 1}
    ambiguous = sorted(name for name, codes in alias_candidates.items() if len(codes) > 1)
    if ambiguous:
        raise SystemExit(f"Ambiguous REFNIS municipality aliases: {ambiguous[:20]}")

    ref_wb.close()
    rva_book = xlrd.open_workbook(rva_path, on_demand=True)

    result_by_id: dict[str, dict[str, list[Any]]] = {
        code: {
            "jobSeekingFullUnemployedByYear": [],
            "nonJobSeekingFullUnemployedByYear": [],
            "totalFullUnemployedByYear": [],
            "jobSeekingSuppressedByYear": [],
            "totalSuppressedByYear": [],
        }
        for code in current_codes
    }

    for year in YEARS:
        if str(year) not in rva_book.sheet_names():
            raise SystemExit(f"Missing RVA worksheet for {year}")
        sheet = rva_book.sheet_by_name(str(year))
        seen_codes: set[str] = set()
        for row_index in range(6, sheet.nrows):
            source_name = str(sheet.cell_value(row_index, 0)).strip()
            if not source_name:
                continue
            code = aliases.get(normalize_name(source_name))
            if not code:
                continue  # national, regional, provincial and arrondissement aggregates

            if code in seen_codes:
                raise SystemExit(f"Duplicate RVA municipality row for NIS {code} in {year}: {source_name}")
            seen_codes.add(code)

            # Column 7 is UVW-WZ (job-seeking full unemployment benefit recipients),
            # column 12 is UVW-NWZ, and column 13 is their combined total.
            job_value, job_suppressed = parse_average(sheet.cell_value(row_index, 7))
            non_job_value, _ = parse_average(sheet.cell_value(row_index, 12))
            total_value, total_suppressed = parse_average(sheet.cell_value(row_index, 13))
            if job_value is not None and non_job_value is not None and total_value is not None:
                if abs(job_value + non_job_value - total_value) > 0.2:
                    raise SystemExit(f"RVA status totals do not reconcile for NIS {code} in {year}")

            target = result_by_id[code]
            target["jobSeekingFullUnemployedByYear"].append(job_value)
            target["nonJobSeekingFullUnemployedByYear"].append(non_job_value)
            target["totalFullUnemployedByYear"].append(total_value)
            target["jobSeekingSuppressedByYear"].append(job_suppressed)
            target["totalSuppressedByYear"].append(total_suppressed)

        missing = sorted(current_codes - seen_codes)
        if missing or len(seen_codes) != 565:
            raise SystemExit(
                f"{year}: expected 565 municipalities, found {len(seen_codes)}; "
                f"missing NIS codes: {missing[:20]}"
            )
        print(f"{year}: matched 565/565 municipalities")

    rva_book.release_resources()

    output_rows = []
    for code, values in sorted(result_by_id.items()):
        output_rows.append({
            "id": code,
            "name": municipality_by_id[code]["name"],
            **values,
        })

    result = {
        "metadata": {
            "datasetId": "rva-full-unemployment-municipality-2017-2026",
            "title": "Volledige werkloosheid per gemeente en statuut",
            "publisher": "RVA (Rijksdienst voor Arbeidsvoorziening)",
            "sourcePage": RVA_PAGE,
            "sourceFile": RVA_URL,
            "refnisFile": REFNIS_URL,
            "license": "RVA statistics may be reused free of charge for private, association, scientific and commercial purposes; cite the RVA source and the update date.",
            "attribution": "Source: RVA, Volledige werkloosheid per gemeente en statuut, annual averages; latest workbook update October 2026.",
            "referencePeriod": "Annual averages 2017-2026; 2026 data updated through October 2026.",
            "geography": "565 current Belgian municipalities, matched to five-character NIS codes using the official 2025 bilingual REFNIS nomenclature.",
            "retrievedAt": datetime.now(timezone.utc).isoformat(),
            "recordCount": len(output_rows),
            "yearCount": len(YEARS),
            "years": YEARS,
            "measure": "UVW-WZ: average monthly number of fully unemployed benefit recipients registered as jobseekers. This is an administrative count, not the ILO unemployment rate and not all jobseekers.",
            "suppression": "Values reported by the RVA as <10 or left blank are stored as null; <10 values are flagged separately. No value is imputed.",
            "method": "The RVA workbook has municipality names but no NIS codes. Names were matched to the current municipality codes using Dutch/German REFNIS names, with unambiguous French aliases as a fallback. Every year matched 565/565 municipalities; where all status values are present, UVW-WZ plus UVW-NWZ reconciles to the workbook total.",
            "caveats": "The 2026 unemployment-benefit reform changes eligibility and the composition of UVW-WZ; comparisons between 2026 and earlier years require care."
        },
        "municipalities": output_rows,
    }

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Downloaded RVA workbook: {len(rva_bytes):,} bytes; REFNIS: {len(refnis_bytes):,} bytes.")
    print(f"Validated {len(output_rows)} municipalities across {len(YEARS)} years.")
    print(f"Output: {OUTPUT_PATH.relative_to(ROOT)} ({OUTPUT_PATH.stat().st_size:,} bytes)")

    for path in (rva_path, refnis_path):
        path.unlink(missing_ok=True)
    temp_dir.rmdir()


if __name__ == "__main__":
    main()
