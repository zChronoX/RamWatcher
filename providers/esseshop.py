import re
import time
from bs4 import BeautifulSoup
from curl_cffi import requests as cf_requests
from config import TARGET_SKUS
from models import Listing

ESSESHOP_BASE = "https://www.esseshop.it"
ESSESHOP_RAM_URL = f"{ESSESHOP_BASE}/componenti-hardware-memorie-c-244-514.html"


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


def _scan_page(url: str, seen_urls: set[str]) -> tuple[list[Listing], list[str]]:
    found: list[Listing] = []
    extra_pages: list[str] = []

    resp = cf_requests.get(url, impersonate="chrome", timeout=20)
    if resp.status_code != 200:
        print(f"[Esseshop] {url}: HTTP {resp.status_code}")
        return found, extra_pages

    soup = BeautifulSoup(resp.text, "html.parser")

    # Cerca link di sottocategoria DDR4 / Corsair nella pagina principale
    for a in soup.select("a[href]"):
        href = a.get("href", "")
        href_low = href.lower()
        if "ddr4" in href_low and "corsair" in href_low and "-p-" not in href_low:
            full = href if href.startswith("http") else f"{ESSESHOP_BASE}/{href.lstrip('/')}"
            if full not in extra_pages:
                extra_pages.append(full)

    prod_links = soup.select('a[href*="-p-"]')
    for link in prod_links:
        href = link.get("href", "")
        if not re.search(r"-p-\d+\.html", href):
            continue
        full_url = href if href.startswith("http") else f"{ESSESHOP_BASE}/{href.lstrip('/')}"
        if full_url in seen_urls:
            continue

        container = link.find_parent(["article", "li", "div"])
        box_text = container.get_text(" ", strip=True) if container else link.get_text(" ", strip=True)
        if "€" not in box_text and container and container.parent:
            box_text = container.parent.get_text(" ", strip=True)

        box_low = box_text.lower()
        if "vengeance" not in box_low or "rgb" not in box_low or "pro" not in box_low:
            continue
        if "non disponibile" in box_low or "esaurito" in box_low:
            continue

        prices = _parse_eur_prices(box_text)
        if not prices:
            continue

        price = prices[-1]
        title = link.get_text(" ", strip=True) or box_text[:120]
        seen_urls.add(full_url)
        is_exact_sku = any(sku.lower() in box_low for sku in TARGET_SKUS)

        print(f"  - {price:.2f} EUR | {title}")
        found.append(
            Listing(
                uid=f"esseshop:{full_url}:{int(price)}",
                source="Esseshop",
                title=title,
                price=price,
                url=full_url,
                query="esseshop-ram",
                description=box_text[:300],
                is_sku_match=is_exact_sku,
            )
        )

    return found, extra_pages


def fetch_listings() -> list[Listing]:
    results: list[Listing] = []
    seen_urls: set[str] = set()

    try:
        items, extra_pages = _scan_page(ESSESHOP_RAM_URL, seen_urls)
        results.extend(items)
    except Exception as exc:
        print(f"[Esseshop] Errore pagina principale: {exc}")
        return []

    for sub_url in extra_pages[:2]:
        time.sleep(1.0)
        try:
            sub_items, _ = _scan_page(sub_url, seen_urls)
            results.extend(sub_items)
        except Exception as exc:
            print(f"[Esseshop] Errore su {sub_url}: {exc}")

    print(f"[Esseshop] Pagine controllate: {1 + len(extra_pages[:2])} -> {len(results)} Vengeance RGB PRO letti")
    return results