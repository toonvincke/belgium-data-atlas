#!/usr/bin/env python3
"""Inspect official Federal Police Safety Monitor 2024 regional PDFs."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.request import Request, urlopen

from pypdf import PdfReader

SOURCES = {
    "Vlaanderen": "https://www.police.be/statistiques/sites/statspol/files/statistics_files_upload/VMS%20Archive/11_VMS%202024/VMS_2024_fr/02_R%C3%A9gions%20-%20Provinces/01_R%C3%A9gions/GEWESTVLAAMS_NL_7.5.pdf",
    "Wallonië": "https://www.politie.be/statistieken/sites/statspol/files/statistics_files_upload/VMS%20Archive/11_VMS%202024/VMS_2024_nl/02_Gewesten_Provincies/GEWESTWAALS_NL_7.5.pdf",
    "Brussel": "https://www.police.be/statistiques/sites/statspol/files/statistics_files_upload/VMS%20Archive/11_VMS%202024/VMS_2024_fr/02_R%C3%A9gions%20-%20Provinces/01_R%C3%A9gions/GEWESTBRUSSEL_NL_7.5.pdf",
}
PATTERNS = [
    "Onveiligheidsgevoel volgens jaar",
    "Onveiligheidsgevoel naar provincies",
    "Plekken in de gemeente vermijden volgens jaar",
    "Plekken in de gemeente vermijden naar provincies",
    "Algemeen onveiligheidsgevoel naar provincies",
]


def main() -> None:
    output = Path("safety-monitor-probe")
    output.mkdir(exist_ok=True)
    report = {"regions": {}}
    for region, url in SOURCES.items():
        request = Request(url, headers={"User-Agent": "BelgiumDataAtlas/1.0"})
        with urlopen(request, timeout=120) as response:
            payload = response.read()
        pdf_path = output / f"{region}.pdf"
        pdf_path.write_bytes(payload)
        reader = PdfReader(str(pdf_path))
        page_hits = []
        all_text = []
        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            all_text.append(f"\n--- PAGE {page_number} ---\n{text}")
            if any(pattern.lower() in text.lower() for pattern in PATTERNS):
                page_hits.append({"page": page_number, "text": text})
        text_path = output / f"{region}.txt"
        text_path.write_text("\n".join(all_text), encoding="utf-8")
        report["regions"][region] = {
            "url": url,
            "bytes": len(payload),
            "pages": len(reader.pages),
            "hits": page_hits,
        }
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
