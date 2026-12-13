import re
import time
from bs4 import BeautifulSoup
from curl_cffi import requests as cf_requests
from config import MAX_PRICE, MIN_PRICE
from models import Listing

VINTED_BASE = "https://www.vinted.it"
VINTED_QUERIES = [
    "corsair vengeance rgb pro 32gb",
    "corsair vengeance rgb pro 2x16",
]


def _parse_eur_price(text: str) -> float | None:
    matches = re.findall(r"(\d[\d.]*,\d{2})\s*€|€\s*(\d[\d.]*,\d{2})", text)
    for m1, m2 in matches:
        raw = m1 or m2
        cleaned = raw.replace(".", "").replace(",", ".")
        try:
            return float(cleaned)
        except ValueError:
            continue
    return None


def fetch_listings() -> list[Listing]:
    results: list[Listing] = []
    seen_ids: set[str] = set()
    session = cf_requests.Session(impersonate="chrome")

    try:
        session.get(f"{VINTED_BASE}/", timeout=15)
    except Exception as exc:
        print(f"[Vinted.it] Errore inizializzazione sessione: {exc}")
        return []

    for query in VINTED_QUERIES:
        params = {
            "search_text": query,
            "price_from": str(int(MIN_PRICE)),
            "price_to": str(int(MAX_PRICE)),
            "currency": "EUR",
            "order": "newest_first",
        }
        try:
            resp = session.get(f"{VINTED_BASE}/catalog", params=params, timeout=20)
            if resp.status_code != 200:
                print(f"[Vinted.it] Query '{query}': HTTP {resp.status_code}")
                continue
        except Exception as exc:
            print(f"[Vinted.it] Errore su '{query}': {exc}")
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        links = soup.select('a[href*="/items/"]')
        parsed_here = 0

        for link in links:
            href = link.get("href", "")
            m = re.search(r"/items/(\d+)(-[^?&#\"']*)?", href)
            if not m:
                continue

            item_id = m.group(1)
            if item_id in seen_ids:
                continue

            slug = (m.group(2) or "").lstrip("-")
            clean_url = f"{VINTED_BASE}/items/{item_id}-{slug}" if slug else f"{VINTED_BASE}/items/{item_id}"

            # Risale fino al contenitore della card che contiene il prezzo in EUR
            card = link
            card_text = ""
            for _ in range(6):
                parent = card.parent
                if not parent:
                    break
                txt = parent.get_text(" ", strip=True)
                if len(txt) > 700:
                    break
                card = parent
                card_text = txt
                if "€" in card_text:
                    break

            price = _parse_eur_price(card_text)
            if price is None:
                continue

            raw_title = (
                link.get("title")
                or link.get("aria-label")
                or link.get_text(" ", strip=True)
                or slug.replace("-", " ")
            )
            slug_words = slug.replace("-", " ")
            seen_ids.add(item_id)
            parsed_here += 1

            results.append(
                Listing(
                    uid=f"vinted:{item_id}",
                    source="Vinted.it",
                    title=raw_title[:140],
                    price=price,
                    url=clean_url,
                    query=query,
                    description=f"{slug_words} {card_text[:250]}",
                    is_sku_match=False,
                )
            )

        print(f"[Vinted.it] Query '{query}': {parsed_here} annunci letti")
        time.sleep(1.5)

    return results