#!/usr/bin/env python3
"""Read-only probe of official Statbel be.STAT enterprise and bankruptcy views.

The script stores the publisher's page, view metadata and any available export
responses as short-lived CI artifacts. It never writes application data.
"""
from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

import requests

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

    # be.STAT initially renders the highest geographic level (Region). Its
    # context-menu action can expand the hierarchy one level at a time. Try
    # expanding to the lowest level exposed by the source before exporting.
    working_html = page.text if "page" in locals() else ""
    for depth in range(3):
        if not working_html:
            break
        match = re.search(
            r'<a[^>]+onclick="[^"]*PrimeFaces\\.ab\\(\\{s:&quot;([^&]+)&quot;[^"]*?'
            r'EXPAND_ALL[^"]*?level&quot;,value:&quot;([^&]+)&quot;[^"]*?\\}\\);return false;"',
            working_html,
            re.I,
        )
        if not match:
            break
        source_id, level = match.groups()
        table_match = re.search(r'<form id="table_form1".*?</form>', working_html, re.S)
        view_state_match = re.search(r'<input[^>]+name="javax\\.faces\\.ViewState"[^>]+value="([^"]+)"', table_match.group(0) if table_match else "")
        if not view_state_match:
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
            "javax.faces.ViewState": view_state_match.group(1),
        }
        try:
            ajax = session.post(
                page_url,
                data=payload,
                headers={"Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest"},
                timeout=90,
            )
            record.setdefault("expansion", []).append({
                "level": level,
                "status": ajax.status_code,
                "content_type": ajax.headers.get("content-type"),
                "preview": ajax.text[:1200],
            })
            if ajax.status_code != 200:
                break
            updated = re.search(r'<update id="crosstable"><!\\[CDATA\\[(.*?)\\]\\]></update>', ajax.text, re.S)
            if updated:
                working_html = updated.group(1)
            else:
                record["expansion"][-1]["error"] = "No crosstable update returned"
                break
            (OUT / f"{key}-expanded-{depth + 1}.html").write_text(working_html, encoding="utf-8")
        except Exception as exc:
            record.setdefault("expansion", []).append({"level": level, "error": repr(exc)})
            break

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
    report["views"][key] = record

(OUT / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({
    key: {name: {k: v for k, v in value.items() if k != "preview"} if isinstance(value, dict) else value
          for name, value in rec["requests"].items()}
    for key, rec in report["views"].items()
}, indent=2, ensure_ascii=False))
