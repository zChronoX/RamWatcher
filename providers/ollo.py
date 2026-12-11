import re
from bs4 import BeautifulSoup
from curl_cffi import requests as cf_requests
from config import TARGET_SKUS
from models import Listing

OLLO_BASE = "https://www.ollo.it"
OLLO_CORSAIR_RAM_URL = f"{OLLO_BASE}/memoria-ram-corsair/b_206/c_189"


def _parse_ollo_prices(text: str) -> list[float]:
    # Ollo usa sia "578,80 €" sia "578'80 €"
    matches = re.findall(
        r"(?:€\s*)(\d[\d.]*[,']\d{2})|(\d[\d.]*[,']\d{2})\s*€",
        text,
    )
    prices: list[float] = []
    for m1, m2 in matches:
        raw = m1 or m2
        cleaned = raw.replace(".", "").replace(",", ".").replace("'", ".")
        try:
            prices.append(float(cleaned))
        except ValueError:
            continue
    return prices


def fetch_listings() -> list[Listing]:
    results: list[Listing] = []
    seen_urls: set[str] = set()

    try:
        resp = cf_requests.get(OLLO_CORSAIR_RAM_URL, impersonate="chrome", timeout=20)
        if resp.status_code != 200:
            print(f"[Ollo Store] HTTP {resp.status_code}")
            return []
    except Exception as exc:
        print(f"[Ollo Store] Errore: {exc}")
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    links = soup.select('a[href*="/p_"]')
    scanned = 0

    for link in links:
        href = link.get("href", "")
        if not href:
            continue
        full_url = href if href.startswith("http") else f"{OLLO_BASE}{href}"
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

        prices = _parse_ollo_prices(box_text)
        if not prices:
            continue

        # Su Ollo il primo prezzo e quello scontato, il secondo il barrato
        price = prices[0]
        title = link.get_text(" ", strip=True) or box_text[:120]
        seen_urls.add(full_url)
        scanned += 1

        is_exact_sku = any(sku.lower() in box_low for sku in TARGET_SKUS)
        print(f"  - {price:.2f} EUR | {title}")
        results.append(
            Listing(
                uid=f"ollo:{full_url}:{int(price)}",
                source="Ollo Store",
                title=title,
                price=price,
                url=full_url,
                query="ollo-corsair-ram",
                description=box_text[:300],
                is_sku_match=is_exact_sku,
            )
        )

    print(f"[Ollo Store] Link prodotto: {len(links)} -> {scanned} Vengeance RGB PRO letti")
    return results