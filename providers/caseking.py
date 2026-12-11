import re
import time
from bs4 import BeautifulSoup
from curl_cffi import requests as cf_requests
from config import TARGET_SKUS
from models import Listing

CASEKING_BASE = "https://www.caseking.de"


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


def fetch_listings() -> list[Listing]:
    results: list[Listing] = []
    seen_urls: set[str] = set()

    for sku in TARGET_SKUS:
        try:
            resp = cf_requests.get(
                f"{CASEKING_BASE}/search",
                params={"q": sku},
                impersonate="chrome",
                timeout=20,
            )
            if resp.status_code != 200:
                print(f"[Caseking DE] {sku}: HTTP {resp.status_code}")
                continue
        except Exception as exc:
            print(f"[Caseking DE] Errore su {sku}: {exc}")
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        tiles = soup.select("div.product-tile, div.product, article[data-pid]")
        found_here = 0

        for tile in tiles:
            link_el = tile.select_one("a.link, .pdp-link a, h2 a, h3 a, a[href]")
            if not link_el:
                continue

            href = link_el.get("href", "")
            if not href or href.startswith("#"):
                continue
            full_url = href if href.startswith("http") else f"{CASEKING_BASE}{href}"
            if full_url in seen_urls:
                continue

            box_text = tile.get_text(" ", strip=True)
            box_low = box_text.lower()
            if (
                "ausverkauft" in box_low
                or "nicht verfügbar" in box_low
                or "nicht auf lager" in box_low
            ):
                continue

            prices = _parse_eur_prices(box_text)
            if not prices:
                continue

            title = link_el.get_text(" ", strip=True) or box_text[:120]
            price = prices[-1]
            seen_urls.add(full_url)
            found_here += 1

            is_exact_sku = sku.lower() in box_low
            print(f"  - {price:.2f} EUR | {title}")
            results.append(
                Listing(
                    uid=f"caseking:{full_url}:{int(price)}",
                    source="Caseking DE",
                    title=title,
                    price=price,
                    url=full_url,
                    query=sku,
                    description=box_text[:300],
                    is_sku_match=is_exact_sku,
                )
            )

        print(f"[Caseking DE] {sku}: {len(tiles)} card -> {found_here} disponibili")
        time.sleep(1.2)

    return results