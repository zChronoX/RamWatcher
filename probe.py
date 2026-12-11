from curl_cffi import requests as cf_requests

TARGETS = [
    (
        "HWUpgrade Mercatino",
        "https://www.hwupgrade.it/forum/forumdisplay.php?f=45",
    ),
    (
        "Esseshop RAM",
        "https://www.esseshop.it/componenti-hardware-memorie-c-244-514.html",
    ),
    (
        "Ollo Store",
        "https://www.ollo.it/corsair-vengeance-rgb-pro-16gb-ddr4-3200mhz-c16-nero-compatibile-icue/p_720836",
    ),
    (
        "Galaxus IT (search)",
        "https://www.galaxus.it/it/search?q=CMW32GX4M2E3200C16W",
    ),
    (
        "Galaxus IT (item)",
        "https://www.galaxus.it/it/s1/product/14853901",
    ),
    (
        "Caseking DE",
        "https://www.caseking.de/search?q=CMW32GX4M2E3200C16W",
    ),
    (
        "Computeruniverse",
        "https://www.computeruniverse.net/en/search?query=CMW32GX4M2E3200C16W",
    ),
]

BLOCK_MARKERS = [
    "just a moment",
    "attention required",
    "cf-browser-verification",
    "enable javascript and cookies",
    "captcha",
    "access denied",
    "datadome",
    "verify you are human",
]


def probe_vinted() -> None:
    try:
        session = cf_requests.Session(impersonate="chrome")
        home = session.get("https://www.vinted.it/", timeout=15)
        api_url = (
            "https://www.vinted.it/api/v2/catalog/items"
            "?search_text=corsair+vengeance+rgb+pro&price_to=200&currency=EUR&order=newest_first&per_page=10"
        )
        resp = session.get(
            api_url,
            headers={"Accept": "application/json", "Referer": "https://www.vinted.it/"},
            timeout=15,
        )
        items_count = 0
        if resp.status_code == 200:
            try:
                items_count = len(resp.json().get("items") or [])
            except Exception:
                items_count = -1
        status = "OK" if resp.status_code == 200 and items_count >= 0 else "BLOCCATO"
        print(
            f"{'Vinted IT API':21} | home={home.status_code} api={resp.status_code} | "
            f"{status:8} | items={items_count} | len={len(resp.text)}"
        )
    except Exception as exc:
        print(f"{'Vinted IT API':21} | ERRORE: {exc}")


def run_probe() -> None:
    print("Avvio test sui 7 nuovi siti da GitHub Actions...\n")
    probe_vinted()

    for name, url in TARGETS:
        try:
            resp = cf_requests.get(url, impersonate="chrome", timeout=20)
            body_low = resp.text[:5000].lower()
            blocked = any(marker in body_low for marker in BLOCK_MARKERS)
            status = "BLOCCATO" if (resp.status_code != 200 or blocked) else "OK"
            extra = ""
            if "esseshop" in name.lower() and status == "OK":
                has_corsair = "corsair" in resp.text.lower()
                extra = f" | corsair_presente={has_corsair}"
            print(
                f"{name:21} | HTTP {resp.status_code:3} | {status:8} | len={len(resp.text)}{extra}"
            )
        except Exception as exc:
            print(f"{name:21} | ERRORE: {exc}")


if __name__ == "__main__":
    run_probe()