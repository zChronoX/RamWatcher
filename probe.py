from curl_cffi import requests as cf_requests

TARGETS = [
    (
        "Wallapop API",
        "https://api.wallapop.com/api/v3/search?source=search_box&keywords=corsair+vengeance+rgb+pro&latitude=45.4642&longitude=9.1900",
        {"X-DeviceOS": "0", "Accept": "application/json"},
    ),
    (
        "Nexths IT",
        "https://www.nexths.it/Products/getSkuFromLev/page/1/l0/Hardware%20Software/l1/Memorie%20Ram",
        {},
    ),
    (
        "Esseshop",
        "https://www.esseshop.it/componenti-hardware-memorie-c-244-514.html",
        {},
    ),
]


def run_probe() -> None:
    print("Test extra (Wallapop, Nexths, Esseshop)...\n")
    for name, url, extra_headers in TARGETS:
        try:
            resp = cf_requests.get(url, headers=extra_headers, impersonate="chrome", timeout=15)
            print(f"{name:15} | HTTP {resp.status_code} | len={len(resp.text)}")
        except Exception as exc:
            print(f"{name:15} | ERRORE: {exc}")


if __name__ == "__main__":
    run_probe()