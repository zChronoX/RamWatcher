import re
import time
from bs4 import BeautifulSoup
from curl_cffi import requests as cf_requests
from config import TARGET_SKUS
from models import Listing

DRAKO_SEARCH = "https://www.drako.it/drako_catalog/advanced_search_result.php"


def _parse_eur_prices(text: str) -> list[float]:
    matches = re.findall(r"(?:€|eur)\s*(\d[\d.]*,\d{2})|(\d[\d.]*,\d{2})\s*(?:€|eur)", text, re.IGNORECASE)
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
                DRAKO_SEARCH,
                params={"keywords": sku},
                impersonate="chrome",
                timeout=20,
            )
            if resp.status_code != 200:
                print(f"[Drako] {sku}: HTTP {resp.status_code}")
                continue
        except Exception as exc:
            print(f"[Drako] Errore su {sku}: {exc}")
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        links = soup.select('a[href*="product_info.php?products_id="]')
        found_here = 0

        for link in links:
            title = link.get_text(" ", strip=True)
            href = link.get("href", "")
            if not title or len(title) < 12 or href in seen_urls:
                continue

            container = link.find_parent(["tr", "li", "div"])
            box_text = container.get_text(" ", strip=True) if container else title
            if "€" not in box_text and container and container.parent:
                box_text = container.parent.get_text(" ", strip=True)

            box_low = box_text.lower()
            if "fuori catalogo" in box_low or "non ordinabile" in box_low or "esaurito" in box_low:
                continue

            prices = _parse_eur_prices(box_text)
            if not prices:
                continue

            # Se c'e un prezzo barrato + scontato, l'ultimo e di solito il prezzo finale
            price = prices[-1]
            seen_urls.add(href)
            found_here += 1

            is_exact_sku = sku.lower() in box_low
            print(f"  - {price:.2f} EUR | {title}")
            results.append(
                Listing(
                    uid=f"drako:{href}:{int(price)}",
                    source="Drako.it",
                    title=title,
                    price=price,
                    url=href,
                    query=sku,
                    description=box_text[:300],
                    is_sku_match=is_exact_sku,
                )
            )

        print(f"[Drako] {sku}: {found_here} prodotti disponibili letti")
        time.sleep(1.2)

    return results