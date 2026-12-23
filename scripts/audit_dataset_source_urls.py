#!/usr/bin/env python3
"""Audit every distinct dataset source URL in the canonical catalogue."""
from __future__ import annotations

import asyncio
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "src/data/datasets.ts"
OUT = ROOT / "audit-artifacts"
OUT.mkdir(exist_ok=True)
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
IMPORTER_USER_AGENTS = {
    "dofi-cgrs-asylum-national": "Mozilla/5.0 (compatible; BelgiumInsightDataImport/1.0)",
    "statbel-nationality-population": "BelgiumInsight-data-ingestion/1.0",
    "statbel-population-origin": "BelgiumInsight-data-ingestion/1.0",
    "statbel-population-movement": "Belgium-Data-Atlas-data-import/1.0",
    "statbel-nationality-acquisitions": "Mozilla/5.0 (compatible; BelgiumInsightDataImport/1.0)",
    "statbel-building-permits": "Belgium-Data-Atlas-Statbel-Importer/1.0",
    "statbel-census-housing": "Belgium-Data-Atlas-Statbel-Importer/1.0",
    "statbel-cadastral-building-stock": "Belgium-Data-Atlas-Statbel-Importer/1.0",
    "statbel-cadastral-land-area": "Belgium-Data-Atlas-Statbel-Importer/1.0",
    "statbel-real-estate-prices": "Belgium-Data-Atlas-Statbel-Importer/1.0",
}
FILE_EXTENSIONS = {".xlsx", ".xlsm", ".xls", ".pdf", ".zip", ".csv", ".txt", ".json", ".xml", ".geojson"}


class AnchorParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.href = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data):
        if self.href:
            self.text.append(data.strip())

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            text = " ".join(part for part in self.text if part)
            self.links.append({"text": text[:180], "href": self.href})
            self.href = None
            self.text = []


def catalogue_sources():
    source = CATALOGUE.read_text(encoding="utf-8")
    blocks = re.finditer(r'\{\s*id:\s*"([^"]+)"(?P<body>.*?)(?=\n\s*\},)', source, re.S)
    grouped = defaultdict(list)
    for match in blocks:
        body = match.group("body")
        title_match = re.search(r'title:\s*"([^"]+)"', body)
        url_match = re.search(r'sourceUrl:\s*"([^"]+)"', body)
        if not url_match:
            continue
        grouped[url_match.group(1)].append({
            "id": match.group(1),
            "title": title_match.group(1) if title_match else match.group(1),
        })
    return grouped


def looks_blocked(text: str, status: int | None) -> bool:
    lowered = text[:12000].casefold()
    markers = (
        "request rejected", "access denied", "verify you are human",
        "checking your browser", "just a moment", "captcha",
        "automated requests", "bot detection",
    )
    return (status is not None and status in {401, 403, 429, 503}) or any(marker in lowered for marker in markers)


def inspect_file_signature(extension: str, payload: bytes) -> tuple[bool, str]:
    if extension in {".xlsx", ".xlsm", ".zip"}:
        return payload.startswith(b"PK"), "ZIP/Office Open XML signature"
    if extension == ".xls":
        return payload.startswith(bytes.fromhex("D0CF11E0A1B11AE1")), "OLE Compound File signature"
    if extension == ".pdf":
        return payload.startswith(b"%PDF"), "PDF signature"
    if extension in {".json", ".geojson"}:
        stripped = payload.lstrip()
        return stripped.startswith((b"{", b"[")), "JSON opening token"
    if extension == ".xml":
        return payload.lstrip().startswith(b"<"), "XML opening token"
    if extension in {".csv", ".txt"}:
        sample = payload[:4096]
        try:
            sample.decode("utf-8-sig")
            return not sample.lstrip().lower().startswith((b"<!doctype html", b"<html")), "UTF-8 text sample"
        except UnicodeDecodeError:
            return False, "not valid UTF-8 text"
    return bool(payload), "non-empty response"


def request_source(url: str, entries: list[dict]) -> dict:
    parsed = urlparse(url)
    extension = Path(parsed.path).suffix.casefold()
    is_file = extension in FILE_EXTENSIONS
    session = requests.Session()
    dataset_id = entries[0]["id"] if entries else ""
    request_user_agent = IMPORTER_USER_AGENTS.get(dataset_id, USER_AGENT)
    session.headers.update({
        "User-Agent": request_user_agent,
        "Accept": "text/html,application/xhtml+xml,application/pdf,application/json,*/*",
    })
    result = {
        "requestUserAgent": request_user_agent,
        "url": url,
        "datasets": entries,
        "kind": "file" if is_file else "page-or-api",
        "checkedAt": datetime.now(timezone.utc).isoformat(),
    }
    try:
        response = session.get(
            url,
            timeout=(10, 30),
            stream=is_file,
            allow_redirects=True,
        )
        result.update({
            "httpStatus": response.status_code,
            "finalUrl": response.url,
            "contentType": response.headers.get("content-type"),
            "contentLength": response.headers.get("content-length"),
        })
        if is_file:
            sample = next(response.iter_content(chunk_size=8192), b"")
            valid, signature = inspect_file_signature(extension, sample)
            preview = sample[:300].decode("utf-8", errors="replace")
            result.update({
                "signatureValid": valid,
                "signatureCheck": signature,
                "bytesSampled": len(sample),
                "status": "verified_file" if response.status_code in {200, 206} and valid else "needs_review",
                "manualReviewRequired": response.status_code not in {200, 206} or not valid,
            })
            if not valid:
                result["samplePreview"] = preview
                result["browserFallback"] = "pending"
        else:
            text = response.text
            title_match = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
            parser = AnchorParser()
            parser.feed(text)
            download_links = []
            for link in parser.links:
                absolute = urljoin(response.url, link["href"])
                ext = Path(urlparse(absolute).path).suffix.casefold()
                if ext in FILE_EXTENSIONS or any(word in link["text"].casefold() for word in ("download", "export", "csv", "xlsx")):
                    download_links.append({"text": link["text"], "url": absolute})
            blocked = looks_blocked(text, response.status_code)
            result.update({
                "pageTitle": re.sub(r"\s+", " ", title_match.group(1)).strip()[:240] if title_match else None,
                "downloadLinks": download_links[:40],
                "bodyPreview": re.sub(r"\s+", " ", text[:1800])[:900],
                "status": "blocked_or_challenged" if blocked else ("reachable_page" if response.ok else "needs_review"),
                "manualReviewRequired": blocked or not response.ok,
            })
            if blocked:
                result["browserFallback"] = "pending"
        response.close()
    except Exception as exc:
        result.update({"status": "request_error", "error": repr(exc), "manualReviewRequired": True})
    return result


async def browser_fallback(results: list[dict]) -> None:
    pending = [item for item in results if item.get("browserFallback") == "pending"]
    if not pending:
        return
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        for item in pending:
            page = await browser.new_page(user_agent=USER_AGENT, viewport={"width": 1365, "height": 900})
            try:
                if item.get("kind") == "file":
                    extension = Path(urlparse(item["url"]).path).suffix.casefold()
                    browser_response = None
                    try:
                        async with page.expect_download(timeout=15000) as download_info:
                            try:
                                browser_response = await page.goto(item["url"], wait_until="domcontentloaded", timeout=20000)
                            except Exception:
                                # Chromium reports ERR_ABORTED when navigation becomes a download.
                                pass
                        download = await download_info.value
                        downloaded_path = await download.path()
                        if downloaded_path:
                            with open(downloaded_path, "rb") as downloaded_file:
                                payload = downloaded_file.read(8192)
                        else:
                            payload = b""
                        valid, signature = inspect_file_signature(extension, payload)
                        item["browserFallback"] = {
                            "result": "verified_download_in_browser" if valid else "downloaded_but_signature_invalid",
                            "suggestedFilename": download.suggested_filename,
                            "signatureValid": valid,
                            "signatureCheck": signature,
                            "bytesSampled": len(payload),
                        }
                        if valid:
                            item["manualReviewRequired"] = False
                            item["status"] = "verified_file_in_browser"
                    except Exception as download_error:
                        payload = b""
                        content_type = None
                        browser_status = None
                        if browser_response is not None:
                            browser_status = browser_response.status
                            content_type = browser_response.headers.get("content-type")
                            try:
                                payload = (await browser_response.body())[:8192]
                            except Exception:
                                payload = b""
                        valid, signature = inspect_file_signature(extension, payload)
                        if browser_status and browser_status < 400 and valid:
                            item["browserFallback"] = {
                                "result": "verified_inline_file_in_browser",
                                "status": browser_status,
                                "contentType": content_type,
                                "signatureValid": True,
                                "signatureCheck": signature,
                                "bytesSampled": len(payload),
                            }
                            item["manualReviewRequired"] = False
                            item["status"] = "verified_file_in_browser"
                        else:
                            title = await page.title()
                            try:
                                body = await page.locator("body").inner_text(timeout=5000)
                            except Exception:
                                body = ""
                            blocked = looks_blocked(body, browser_status)
                            item["browserFallback"] = {
                                "result": "browser_download_not_confirmed",
                                "status": browser_status,
                                "contentType": content_type,
                                "title": title[:240],
                                "bodyPreview": re.sub(r"\s+", " ", body[:1200])[:900],
                                "blockedOrChallenged": blocked,
                                "error": repr(download_error),
                            }
                            if blocked:
                                item["status"] = "blocked_or_challenged"
                else:
                    response = await page.goto(item["url"], wait_until="domcontentloaded", timeout=20000)
                    await page.wait_for_timeout(2500)
                    title = await page.title()
                    body = await page.locator("body").inner_text(timeout=8000)
                    status = response.status if response else None
                    blocked = looks_blocked(body, status)
                    item["browserFallback"] = {
                        "status": status,
                        "title": title[:240],
                        "bodyPreview": re.sub(r"\s+", " ", body[:1200])[:900],
                        "result": "still_blocked" if blocked else ("reachable_in_browser" if status and status < 400 else "needs_manual_check"),
                    }
                    if not blocked and status and status < 400:
                        item["manualReviewRequired"] = False
                        item["status"] = "reachable_in_browser"
            except Exception as exc:
                item["browserFallback"] = {"result": "browser_error", "error": repr(exc)}
            finally:
                await page.close()
        await browser.close()


async def main():
    grouped = catalogue_sources()
    results = [request_source(url, entries) for url, entries in sorted(grouped.items())]
    await browser_fallback(results)
    report = {
        "checkedAt": datetime.now(timezone.utc).isoformat(),
        "catalogueRecords": sum(len(entries) for entries in grouped.values()),
        "distinctSourceUrls": len(grouped),
        "statusCounts": {},
        "manualReviewRequired": [],
        "results": results,
    }
    for item in results:
        report["statusCounts"][item["status"]] = report["statusCounts"].get(item["status"], 0) + 1
        if item.get("manualReviewRequired"):
            report["manualReviewRequired"].append({
                "url": item["url"],
                "datasets": item["datasets"],
                "status": item["status"],
                "httpStatus": item.get("httpStatus"),
                "browserFallback": item.get("browserFallback"),
            })
    target = OUT / "dataset-source-url-audit.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "catalogueRecords": report["catalogueRecords"],
        "distinctSourceUrls": report["distinctSourceUrls"],
        "statusCounts": report["statusCounts"],
        "manualReviewCount": len(report["manualReviewRequired"]),
        "manualReviewItems": report["manualReviewRequired"],
        "report": str(target),
    }, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
