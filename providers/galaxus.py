import json
import re
import time
from bs4 import BeautifulSoup
from curl_cffi import requests as cf_requests
from config import TARGET_SKUS
from models import Listing

GALAXUS_BASE = "https://www.galaxus.it"

KNOWN_PRODUCT_URLS = {
    "CMW32GX4M2E3200C16W": f"{GALAXUS_BASE}/it/s1/product/14853901",
}


def _parse_eur_prices(text: str) -> list[float]:
    matches = re.findall(
        r"(?:€|eur)\s*(\d[\d.]*,\d{2})|(\d[\d.]*,\d{2})\s*(?:€|eur)",
        text,
        re.IGNORECASE,
    )
    prices: list[float] = []
    for m1, m2 in matches:
        raw = m1 or m2
        cleaned = raw.replace(".", "").replace(",", ".")
        try:
            prices.append(float(cleaned))
        except ValueError:
            continue
    return prices


def _extract_ld_json(html: str) -> tuple[str | None, float | None, bool]:
    soup = BeautifulSoup(html, "html.parser")
    for script in soup.find_all("script", type="application/ld+json"):
        raw = script.string or script.get_text()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue

        nodes = data if isinstance(data, list) else [data]
        for node in nodes:
            if not isinstance(node, dict) or node.get("@type") != "Product":
                continue
            title = str(node.get("name") or "")
            offers = node.get("offers")
            if isinstance(offers, list) and offers:
                offers = offers[0]
            if not isinstance(offers, dict):
                continue

            avail = str(offers.get("availability") or "")
            in_stock = "OutOfStock" not in avail
            try:
                price = float(str(offers.get("price")).replace(",", "."))
            except (TypeError, ValueError):
                price = None
            return title, price, in_stock
    return None, None, False


def fetch_listings() -> list[Listing]:
    results: list[Listing] = []
    seen_urls: set[str] = set()

    # 1. Schede prodotto note
    for sku, url in KNOWN_PRODUCT_URLS.items():
        try:
            resp = cf_requests.get(url, impersonate="chrome", timeout=20)
            if resp.status_code != 200:
                print(f"[Galaxus IT] {sku} diretto: HTTP {resp.status_code}")
                continue
        except Exception as exc:
            print(f"[Galaxus IT] Errore su {sku} diretto: {exc}")
            continue

        title, price, in_stock = _extract_ld_json(resp.text)
        if price is None:
            prices = _parse_eur_prices(resp.text)
            price = prices[0] if prices else None

        price_str = f"{price:.2f} EUR" if price is not None else "N/D"
        print(f"[Galaxus IT] {sku} diretto: {price_str} (stock={in_stock})")

        if in_stock and price is not None:
            final_url = str(resp.url)
            seen_urls.add(final_url)
            results.append(
                Listing(
                    uid=f"galaxus:{sku}:{int(price)}",
                    source="Galaxus IT",
                    title=title or f"Corsair Vengeance RGB Pro {sku}",
                    price=price,
                    url=final_url,
                    query=sku,
                    is_sku_match=True,
                )
            )
        time.sleep(1.0)

    # 2. Ricerca per tutti gli SKU
    for sku in TARGET_SKUS:
        try:
            resp = cf_requests.get(
                f"{GALAXUS_BASE}/it/search",
                params={"q": sku},
                impersonate="chrome",
                timeout=20,
            )
            if resp.status_code != 200:
                print(f"[Galaxus IT] Search {sku}: HTTP {resp.status_code}")
                continue
        except Exception as exc:
            print(f"[Galaxus IT] Errore search {sku}: {exc}")
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        articles = soup.select("article")
        found_here = 0

        for art in articles:
            link_el = art.select_one('a[href*="/product/"]')
            if not link_el:
                continue

            href = link_el.get("href", "")
            full_url = href if href.startswith("http") else f"{GALAXUS_BASE}{href}"
            if full_url in seen_urls:
                continue

            box_text = art.get_text(" ", strip=True)
            box_low = box_text.lower()
            if "non disponibile" in box_low or "esaurito" in box_low:
                continue

            prices = _parse_eur_prices(box_text)
            if not prices:
                continue

            price = prices[0]
            title = link_el.get("aria-label") or link_el.get_text(" ", strip=True) or box_text[:120]
            seen_urls.add(full_url)
            found_here += 1

            print(f"  - {price:.2f} EUR | {title}")
            results.append(
                Listing(
                    uid=f"galaxus:{full_url}:{int(price)}",
                    source="Galaxus IT",
                    title=title,
                    price=price,
                    url=full_url,
                    query=sku,
                    description=box_text[:300],
                    is_sku_match=(sku.lower() in box_low),
                )
            )

        print(f"[Galaxus IT] Search {sku}: {len(articles)} card -> {found_here} lette")
        time.sleep(1.2)

    return results