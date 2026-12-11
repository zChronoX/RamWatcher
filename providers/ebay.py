import base64
import time
import requests
from config import (
    EBAY_CLIENT_ID,
    EBAY_CLIENT_SECRET,
    MAX_PRICE,
    TARGET_SKUS,
)
from models import Listing

EBAY_TOKEN_URL = "https://api.ebay.com/identity/v1/oauth2/token"
EBAY_SEARCH_URL = "https://api.ebay.com/buy/browse/v1/item_summary/search"


def _get_access_token() -> str:
    creds = f"{EBAY_CLIENT_ID}:{EBAY_CLIENT_SECRET}".encode("utf-8")
    b64 = base64.b64encode(creds).decode("ascii")
    headers = {
        "Authorization": f"Basic {b64}",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    data = {
        "grant_type": "client_credentials",
        "scope": "https://api.ebay.com/oauth/api_scope",
    }
    resp = requests.post(EBAY_TOKEN_URL, headers=headers, data=data, timeout=15)
    resp.raise_for_status()
    return resp.json()["access_token"]


def _extract_total_price(item: dict) -> float | None:
    price_info = item.get("price") or {}
    if price_info.get("currency") != "EUR":
        return None
    try:
        base_price = float(price_info["value"])
    except (KeyError, TypeError, ValueError):
        return None

    shipping = 0.0
    ship_opts = item.get("shippingOptions") or []
    if ship_opts:
        ship_cost = (ship_opts[0] or {}).get("shippingCost") or {}
        if ship_cost.get("currency") == "EUR":
            try:
                shipping = float(ship_cost.get("value", 0.0))
            except (TypeError, ValueError):
                shipping = 0.0

    return base_price + shipping


def fetch_listings() -> list[Listing]:
    if not EBAY_CLIENT_ID or not EBAY_CLIENT_SECRET:
        print("[eBay IT] Chiavi API non ancora configurate, salto.")
        return []

    try:
        token = _get_access_token()
    except Exception as exc:
        print(f"[eBay IT] Errore autenticazione OAuth: {exc}")
        return []

    headers = {
        "Authorization": f"Bearer {token}",
        "X-EBAY-C-MARKETPLACE-ID": "EBAY_IT",
        "Accept-Language": "it-IT",
    }

    queries = list(TARGET_SKUS) + ["corsair vengeance rgb pro 32gb"]
    results: list[Listing] = []
    seen_ids: set[str] = set()

    for query in queries:
        params = {
            "q": query,
            "limit": "50",
            "sort": "newlyListed",
            "filter": f"buyingOptions:{{FIXED_PRICE}},price:[..{int(MAX_PRICE)}],priceCurrency:EUR",
        }
        try:
            resp = requests.get(EBAY_SEARCH_URL, headers=headers, params=params, timeout=15)
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            print(f"[eBay IT] Errore su '{query}': {exc}")
            continue

        items = data.get("itemSummaries") or []
        print(f"[eBay IT] Query '{query}': {len(items)} risultati")

        for item in items:
            item_id = str(item.get("itemId") or "")
            if not item_id or item_id in seen_ids:
                continue

            title = str(item.get("title") or "")
            url = str(item.get("itemWebUrl") or "")
            total_price = _extract_total_price(item)
            if not url or total_price is None:
                continue

            seen_ids.add(item_id)
            title_upper = title.upper()
            is_exact_sku = any(sku in title_upper for sku in TARGET_SKUS)

            results.append(
                Listing(
                    uid=f"ebay:{item_id}",
                    source="eBay.it",
                    title=title,
                    price=total_price,
                    url=url,
                    query=query,
                    is_sku_match=is_exact_sku,
                )
            )
        time.sleep(1.0)

    return results