#!/usr/bin/env python3
"""Inspect the Federal Police crime-statistics dashboard for reproducible data exports."""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

URLS = [
    "https://www.politie.be/statistieken/nl/criminaliteit/criminele-feiten/grafiek",
    "https://www.politie.be/statistieken/nl/criminaliteit/criminele-feiten/tabel",
    "https://www.politie.be/statistieken/nl/criminaliteit/criminele-feiten/grafiek?nis=23094_4&view=location",
]


def main() -> None:
    output = Path("federal-police-crime-probe")
    output.mkdir(exist_ok=True)
    report = {"pages": []}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        for index, url in enumerate(URLS, start=1):
            page = browser.new_page(viewport={"width": 1440, "height": 1100})
            requests = []
            responses = []
            console = []
            page.on("request", lambda request: requests.append({
                "url": request.url,
                "method": request.method,
                "resourceType": request.resource_type,
            }))
            page.on("response", lambda response: responses.append({
                "url": response.url,
                "status": response.status,
                "contentType": response.headers.get("content-type", ""),
            }))
            page.on("console", lambda message: console.append({
                "type": message.type,
                "text": message.text[:500],
            }))
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=120000)
                page.wait_for_timeout(12000)
                for pattern in [re.compile("alles accepteren|accepteren|aanvaarden|accept all", re.I)]:
                    try:
                        page.get_by_role("button", name=pattern).first.click(timeout=2000)
                        page.wait_for_timeout(1500)
                    except Exception:
                        pass
                page.wait_for_timeout(6000)
                html = page.content()
                (output / f"page-{index}.html").write_text(html, encoding="utf-8")
                try:
                    page.screenshot(path=str(output / f"page-{index}.png"), full_page=True)
                except Exception:
                    pass
                links = page.locator("a").evaluate_all(
                    "(els) => els.map(a => ({text:(a.innerText||a.textContent||'').trim().slice(0,160),href:a.href,download:a.getAttribute('download')}))"
                )
                buttons = page.locator("button").evaluate_all(
                    "(els) => els.map(b => ({text:(b.innerText||b.textContent||'').trim().slice(0,160),aria:b.getAttribute('aria-label'),title:b.title}))"
                )
                selects = page.locator("select").evaluate_all(
                    "(els) => els.map(s => ({name:s.name,id:s.id,aria:s.getAttribute('aria-label'),options:Array.from(s.options).map(o=>({text:o.text,value:o.value})).slice(0,100)}))"
                )
                inputs = page.locator("input").evaluate_all(
                    "(els) => els.map(i => ({type:i.type,name:i.name,id:i.id,placeholder:i.placeholder,value:i.value,aria:i.getAttribute('aria-label'),role:i.getAttribute('role')}))"
                )
                roleControls = page.locator('[role="combobox"], [role="listbox"], [role="option"], [role="button"]').evaluate_all(
                    "(els) => els.slice(0,250).map(e => ({role:e.getAttribute('role'),text:(e.innerText||e.textContent||'').trim().slice(0,120),aria:e.getAttribute('aria-label'),title:e.title}))"
                )
                frames = page.locator("iframe").evaluate_all(
                    "(els) => els.map(f => ({src:f.src,title:f.title}))"
                )
                text = page.locator("body").inner_text(timeout=10000)
                relevant_links = [
                    link for link in links
                    if re.search(r"csv|xlsx|xls|download|export|gegevens|data|tabel", link["text"] + " " + link["href"], re.I)
                ]
                relevant_requests = [
                    request for request in requests
                    if request["resourceType"] in ("xhr", "fetch")
                    or re.search(r"api|json|csv|xlsx|export|data|ajax|views", request["url"], re.I)
                ]
                report["pages"].append({
                    "url": url,
                    "title": page.title(),
                    "finalUrl": page.url,
                    "bodyTextStart": text[:6000],
                    "links": relevant_links[:150],
                    "buttons": buttons[:150],
                    "selects": selects,
                    "inputs": inputs,
                    "roleControls": roleControls,
                    "frames": frames,
                    "requests": relevant_requests[:300],
                    "responses": [
                        item for item in responses
                        if item["contentType"] and (
                            "json" in item["contentType"] or "csv" in item["contentType"]
                            or "excel" in item["contentType"] or "spreadsheet" in item["contentType"]
                        )
                    ][:200],
                    "consoleErrors": [item for item in console if item["type"] == "error"][:30],
                })
            except Exception as error:
                report["pages"].append({"url": url, "error": str(error), "requests": requests[-100:]})
            finally:
                page.close()
        browser.close()
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
