import re
import time
import requests
from config import GENERIC_QUERIES, HTTP_HEADERS, TARGET_SKUS
from models import Listing

SUBITO_API = "https://hades.subito.it/v1/search/items"


def _extract_price(ad: dict) -> float | None:
    for feat in ad.get("features", []):
        if feat.get("uri") == "/price":
            values = feat.get("values", [])
            if values:
                raw = str(values[0].get("key") or values[0].get("value") or "")
                cleaned = re.sub(r"[^\d.,]", "", raw).replace(".", "").replace(",", ".")
                try:
                    return float(cleaned)
                except ValueError:
                    return None
    return None


def fetch_listings() -> list[Listing]:
    results: list[Listing] = []
    seen_local: set[str] = set()
    headers = {**HTTP_HEADERS, "Accept": "application/json"}
    queries = [(sku, True) for sku in TARGET_SKUS] + [
        (q, False) for q in GENERIC_QUERIES
    ]

    for query, is_sku in queries:
        params = {
            "q": query,
            "t": "s",
            "c": "11",
            "sort": "datedesc",
            "lim": "50",
        }
        try:
            resp = requests.get(SUBITO_API, params=params, headers=headers, timeout=15)
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            print(f"[Subito] Errore su '{query}': {exc}")
            continue

        ads = data.get("ads") or data.get("items") or []
        parsed_here = 0

        for ad in ads:
            ad_id = str(ad.get("urn") or ad.get("id") or "")
            if not ad_id or ad_id in seen_local:
                continue

            title = str(ad.get("subject") or "")
            body = str(ad.get("body") or "")
            url = (ad.get("urls") or {}).get("default", "")
            price = _extract_price(ad)

            if not url or price is None:
                continue

            seen_local.add(ad_id)
            parsed_here += 1
            results.append(
                Listing(
                    uid=f"subito:{ad_id}",
                    source="Subito.it",
                    title=title,
                    price=price,
                    url=url,
                    query=query,
                    description=body,
                    is_sku_match=is_sku,
                )
            )

        print(f"[Subito] Query '{query}': {len(ads)} grezzi -> {parsed_here} letti")
        if ads and parsed_here == 0:
            print(f"[Subito DEBUG] Chiavi primo annuncio: {list(ads[0].keys())}")

        time.sleep(1.2)

    return results