import json
import time
from bs4 import BeautifulSoup
from curl_cffi import requests as cf_requests
from models import Listing

CORSAIR_URLS = {
    "CMW32GX4M2E3200C16W": (
        "https://www.corsair.com/it/it/p/memory/cmw32gx4m2e3200c16w/"
        "vengeancea-rgb-pro-32gb-2-x-16gb-ddr4-dram-3200mhz-c16-memory-kit-a-white-cmw32gx4m2e3200c16w"
    ),
    "CMW32GX4M2C3200C16W": (
        "https://www.corsair.com/it/it/p/memory/cmw32gx4m2c3200c16w/"
        "vengeancea-rgb-pro-32gb-2-x-16gb-ddr4-dram-3200mhz-c16-memory-kit-a-white-cmw32gx4m2c3200c16w"
    ),
}


def _extract_product_data(html: str) -> tuple[str | None, float | None, bool]:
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

            price_raw = offers.get("price")
            availability = str(offers.get("availability") or "")
            in_stock = "InStock" in availability

            try:
                price = float(str(price_raw).replace(",", "."))
            except (TypeError, ValueError):
                price = None

            return title, price, in_stock

    return None, None, False


def fetch_listings() -> list[Listing]:
    results: list[Listing] = []

    for sku, url in CORSAIR_URLS.items():
        try:
            resp = cf_requests.get(url, impersonate="chrome", timeout=20)
            if resp.status_code != 200:
                print(f"[Corsair IT] {sku}: HTTP {resp.status_code}")
                continue
        except Exception as exc:
            print(f"[Corsair IT] Errore su {sku}: {exc}")
            continue

        title, price, in_stock = _extract_product_data(resp.text)
        status = "disponibile" if in_stock else "esaurito"
        price_str = f"{price:.2f} EUR" if price is not None else "N/D"
        print(f"[Corsair IT] {sku}: {price_str} ({status})")

        if in_stock and price is not None:
            results.append(
                Listing(
                    uid=f"corsair:{sku}:{int(price)}",
                    source="Corsair IT",
                    title=title or f"Corsair Vengeance RGB PRO {sku}",
                    price=price,
                    url=str(resp.url),
                    query=sku,
                    is_sku_match=True,
                )
            )
        time.sleep(1.0)

    return results