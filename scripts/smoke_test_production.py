#!/usr/bin/env python3
"""Headless-browser smoke test of the deployed Belgium Insight Worker."""
from __future__ import annotations

import asyncio
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.async_api import async_playwright

BASE_URL = os.environ.get("PRODUCTION_URL", "https://belgium-data-atlas.toonv12.workers.dev").rstrip("/")
ROUTES = [
    "/",
    "/statistics",
    "/database",
    "/intelligence",
    "/layers/population",
    "/layers/rail",
    "/layers/transitStops",
]
OUT = Path("audit-artifacts")
OUT.mkdir(exist_ok=True)
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def is_challenge(status: int | None, text: str, title: str) -> bool:
    sample = (title + " " + text[:5000]).casefold()
    return (status in {401, 403, 429, 503}) or any(
        marker in sample for marker in (
            "just a moment", "checking your browser", "verify you are human",
            "request rejected", "access denied", "cloudflare",
        )
    )


async def main():
    report = {
        "baseUrl": BASE_URL,
        "checkedAt": datetime.now(timezone.utc).isoformat(),
        "routes": [],
        "overall": "not_started",
        "manualReviewRequired": [],
    }
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent=USER_AGENT,
            viewport={"width": 1365, "height": 900},
            device_scale_factor=1,
        )
        for route in ROUTES:
            page = await context.new_page()
            console_errors = []
            page_errors = []
            failed_requests = []
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda exc: page_errors.append(str(exc)))
            page.on("requestfailed", lambda req: failed_requests.append({"url": req.url, "failure": req.failure}))
            item = {"route": route, "url": BASE_URL + route}
            try:
                response = await page.goto(item["url"], wait_until="domcontentloaded", timeout=60000)
                await page.wait_for_timeout(2500)
                status = response.status if response else None
                title = await page.title()
                body = await page.locator("body").inner_text(timeout=10000)
                challenge = is_challenge(status, body, title)
                item.update({
                    "httpStatus": status,
                    "finalUrl": page.url,
                    "title": title[:240],
                    "bodyLength": len(body),
                    "bodyPreview": re.sub(r"\s+", " ", body[:1600])[:1200],
                    "challengeOrBlock": challenge,
                })
                if challenge:
                    item["status"] = "blocked_by_edge_or_browser_integrity"
                    item["manualReviewRequired"] = True
                elif status and status < 400 and len(body.strip()) > 40:
                    item["status"] = "loaded"
                    item["manualReviewRequired"] = False

                    # Confirm a hard refresh of the deep link returns the same route.
                    reload_response = await page.reload(wait_until="domcontentloaded", timeout=60000)
                    item["reloadStatus"] = reload_response.status if reload_response else None
                    item["reloadUrl"] = page.url

                    # Exercise the core map interactions on the explore route.
                    if route == "/":
                        search = page.get_by_label("Steden en gemeenten zoeken")
                        await search.fill("Antwerpen")
                        antwerp = page.get_by_role("button", name=re.compile("^Antwerpen"))
                        await antwerp.first.click()
                        raw_municipality = parse_qs(urlparse(page.url).query).get("m", [""])[0]
                        try:
                            selected_nis = json.loads(raw_municipality)
                        except json.JSONDecodeError:
                            selected_nis = raw_municipality
                        item["municipalitySelection"] = {
                            "urlContainsNis": str(selected_nis) == "11002",
                            "selectedButtonPressed": await page.get_by_role("button", name=re.compile("^Antwerpen")).first.get_attribute("aria-pressed"),
                            "url": page.url,
                        }
                        if not item["municipalitySelection"]["urlContainsNis"]:
                            item.setdefault("findings", []).append("municipality_search_selection_not_reflected_in_url")
                        if item["municipalitySelection"]["selectedButtonPressed"] not in {"true", None}:
                            item.setdefault("findings", []).append("municipality_selection_state_not_confirmed")

                        # Verify that the selected municipality survives a hard refresh of the deep link.
                        selection_reload = await page.reload(wait_until="domcontentloaded", timeout=60000)
                        item["municipalitySelection"]["selectionReloadStatus"] = selection_reload.status if selection_reload else None
                        item["municipalitySelection"]["selectionReloadUrl"] = page.url
                        try:
                            await page.get_by_role("heading", name="Antwerpen", exact=True).wait_for(state="visible", timeout=15000)
                            item["municipalitySelection"]["selectionSurvivesReload"] = True
                        except Exception:
                            item["municipalitySelection"]["selectionSurvivesReload"] = False
                        if not item["municipalitySelection"]["selectionSurvivesReload"]:
                            item.setdefault("findings", []).append("municipality_selection_not_restored_after_reload")
                        population_switch = page.get_by_role("switch", name="Bevolking")
                        initial_switch_state = await population_switch.is_checked()
                        await population_switch.click()
                        switched_off = not await population_switch.is_checked()
                        await population_switch.click()
                        switched_on = await population_switch.is_checked()
                        item["layerToggle"] = {
                            "initiallyChecked": initial_switch_state,
                            "turnsOff": switched_off,
                            "turnsOn": switched_on,
                        }
                        if not switched_off or not switched_on:
                            item.setdefault("findings", []).append("layer_toggle_did_not_round_trip")
                        await page.get_by_role("button", name="Inzoomen").click()
                        await page.get_by_role("button", name="Uitzoomen").click()
                        await page.get_by_role("button", name="Beeld herstellen").click()
                        item["mapControls"] = "zoom in/out/reset controls responded to clicks"

                    # Narrow viewport overflow check.
                    await page.set_viewport_size({"width": 390, "height": 844})
                    await page.wait_for_timeout(500)
                    item["mobile"] = await page.evaluate("""() => ({
                      viewportWidth: window.innerWidth,
                      documentWidth: document.documentElement.scrollWidth,
                      horizontalOverflow: document.documentElement.scrollWidth > window.innerWidth + 1,
                      bodyHeight: document.body.scrollHeight
                    })""")
                    if item["mobile"]["horizontalOverflow"]:
                        item.setdefault("findings", []).append("mobile_horizontal_overflow")

                    # Keyboard focus smoke check.
                    await page.keyboard.press("Tab")
                    item["keyboardFirstFocus"] = await page.evaluate("""() => {
                      const el = document.activeElement;
                      if (!el) return null;
                      const rect = el.getBoundingClientRect();
                      const style = getComputedStyle(el);
                      return {
                        tag: el.tagName,
                        role: el.getAttribute('role'),
                        ariaLabel: el.getAttribute('aria-label'),
                        text: (el.innerText || el.textContent || '').trim().slice(0, 100),
                        visible: rect.width > 0 && rect.height > 0,
                        outlineStyle: style.outlineStyle,
                        outlineWidth: style.outlineWidth
                      };
                    }""")
                    if not item["keyboardFirstFocus"] or not item["keyboardFirstFocus"]["visible"]:
                        item.setdefault("findings", []).append("keyboard_first_focus_not_visible")

                    # Accessibility scan; violations are reported for manual triage.
                    try:
                        await page.add_script_tag(path="node_modules/axe-core/axe.min.js")
                        item["axe"] = await page.evaluate("""async () => {
                          const result = await axe.run(document, {
                            runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] }
                          });
                          return {
                            violationCount: result.violations.length,
                            violations: result.violations.map(v => ({
                              id: v.id, impact: v.impact, description: v.description,
                              nodeCount: v.nodes.length,
                              examples: v.nodes.slice(0, 3).map(n => ({
                                target: n.target, summary: n.failureSummary
                              }))
                            }))
                          };
                        }""")
                    except Exception as exc:
                        item["axe"] = {"error": repr(exc)}

                    item["consoleErrors"] = console_errors[:20]
                    item["pageErrors"] = page_errors[:20]
                    item["failedRequests"] = failed_requests[:20]
                    if console_errors:
                        item.setdefault("findings", []).append("browser_console_errors")
                    if page_errors:
                        item.setdefault("findings", []).append("uncaught_page_errors")
                    if failed_requests:
                        item.setdefault("findings", []).append("failed_network_requests")
                    page_text = body.casefold()
                    item["sourceAttributionVisible"] = any(token in page_text for token in ("statbel", "bron:", "source:"))
                    item["vatSnapshotVisible"] = "actieve btw-plichtige ondernemingen" in page_text
                    if route in {"/statistics", "/database", "/layers/population"} and not item["sourceAttributionVisible"]:
                        item.setdefault("findings", []).append("source_attribution_not_visible_on_key_route")
                    if item.get("axe", {}).get("violationCount", 0):
                        item.setdefault("findings", []).append("axe_accessibility_violations")
                else:
                    item["status"] = "http_or_content_failure"
                    item["manualReviewRequired"] = True
            except Exception as exc:
                item.update({"status": "navigation_error", "error": repr(exc), "manualReviewRequired": True})
            if item.get("findings"):
                item["manualReviewRequired"] = True
            report["routes"].append(item)
            if item.get("manualReviewRequired"):
                report["manualReviewRequired"].append(route)
            await page.close()
        await browser.close()

    loaded = [item for item in report["routes"] if item.get("status") == "loaded"]
    blocked = [item for item in report["routes"] if item.get("status") == "blocked_by_edge_or_browser_integrity"]
    report["vatSnapshotVisibleInProduction"] = any(item.get("vatSnapshotVisible") for item in report["routes"])
    if not report["vatSnapshotVisibleInProduction"]:
        report["manualReviewRequired"].append("production_deployment_version_not_confirmed")
    if loaded:
        report["overall"] = "browser_accessible_with_findings" if report["manualReviewRequired"] else "browser_accessible"
    elif blocked:
        report["overall"] = "blocked_by_edge_or_browser_integrity"
    else:
        report["overall"] = "unreachable"
    target = OUT / "production-browser-smoke.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "overall": report["overall"],
        "loadedRoutes": len(loaded),
        "blockedRoutes": len(blocked),
        "manualReviewRequired": report["manualReviewRequired"],
        "report": str(target),
    }, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
