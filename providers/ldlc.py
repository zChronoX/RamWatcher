import re
import time
from bs4 import BeautifulSoup
from curl_cffi import requests as cf_requests
from config import TARGET_SKUS
from models import Listing

LDLC_BASE = "https://www.ldlc.com"


def _parse_ldlc_price(text: str) -> float | None:
    # LDLC formatta i prezzi come "389€95" o "389,95 €"
    m = re.search(r"(\d[\d\s.]*)\s*€\s*(\d{2})?", text)
    if m:
        whole = re.sub(r"[^\d]", "", m.group(1))
        cents = m.group(2) or "00"
        if whole:
            return float(f"{whole}.{cents}")
    m2 = re.search(r"(\d[\d\s.]*),(\d{2})\s*€", text)
    if m2:
        whole = re.sub(r"[^\d]", "", m2.group(1))
        return float(f"{whole}.{m2.group(2)}")
    return None


def fetch_listings() -> list[Listing]:
    results: list[Listing] = []
    seen_urls: set[str] = set()

    for sku in TARGET_SKUS:
        url = f"{LDLC_BASE}/it-it/cerca/{sku}/"
        try:
            resp = cf_requests.get(url, impersonate="chrome", timeout=20)
            if resp.status_code != 200:
                print(f"[LDLC IT] {sku}: HTTP {resp.status_code}")
                continue
        except Exception as exc:
            print(f"[LDLC IT] Errore su {sku}: {exc}")
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        items = soup.select("li.pdt-item")
        print(f"[LDLC IT] {sku}: {len(items)} risultati")

        for item in items:
            link_el = item.select_one("h3.title-3 a, .title-3 a")
            price_el = item.select_one(".price .price, .price")
            if not link_el or not price_el:
                continue

            title = link_el.get_text(" ", strip=True)
            href = link_el.get("href", "")
            full_url = href if href.startswith("http") else f"{LDLC_BASE}{href}"
            if full_url in seen_urls:
                continue

            price = _parse_ldlc_price(price_el.get_text(" ", strip=True))
            if price is None:
                continue

            stock_text = item.get_text(" ", strip=True).lower()
            if "esaurito" in stock_text or "rottura" in stock_text:
                print(f"  - [esaurito] {price:.2f} EUR | {title}")
                continue

            seen_urls.add(full_url)
            print(f"  - {price:.2f} EUR | {title}")
            results.append(
                Listing(
                    uid=f"ldlc:{full_url}:{int(price)}",
                    source="LDLC IT",
                    title=title,
                    price=price,
                    url=full_url,
                    query=sku,
                    is_sku_match=True,
                )
            )
        time.sleep(1.2)

    return results