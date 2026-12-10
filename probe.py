from curl_cffi import requests as cf_requests

TARGETS = [
    ("Trovaprezzi", "https://www.trovaprezzi.it/prezzo_ram_cmw32gx4m2e3200c16w.aspx"),
    ("Geizhals EU", "https://geizhals.eu/?fs=CMW32GX4M2E3200C16W"),
    ("Idealo IT", "https://www.idealo.it/risultati.html?q=CMW32GX4M2E3200C16W"),
    ("LDLC IT", "https://www.ldlc.com/it-it/cerca/CMW32GX4M2E3200C16W/"),
    ("Drako", "https://www.drako.it/drako_catalog/advanced_search_result.php?keywords=CMW32GX4M2E3200C16W"),
    ("BPM-Power", "https://www.bpm-power.com/it/ricerca?k=CMW32GX4M2E3200C16W"),
    ("AK Informatica", "https://shop.akinformatica.it/?s=CMW32GX4M2E3200C16W&post_type=product"),
    ("PcComponentes IT", "https://www.pccomponentes.it/cercare/?query=CMW32GX4M2E3200C16W"),
    ("Ollo Store", "https://www.ollo.it/ricerca?q=CMW32GX4M2E3200C16W"),
    ("RedGaming", "https://redgaming.it/ricerca?controller=search&s=CMW32GX4M2E3200C16W"),
    ("Esseshop", "https://www.esseshop.it/advanced_search_result.php?keywords=CMW32GX4M2E3200C16W"),
    ("Corsair IT", "https://www.corsair.com/it/it/p/memory/cmw32gx4m2e3200c16w/vengeancea-rgb-pro-32gb-2-x-16gb-ddr4-dram-3200mhz-c16-memory-kit-a-white-cmw32gx4m2e3200c16w"),
]

BLOCK_MARKERS = [
    "just a moment",
    "attention required",
    "cf-browser-verification",
    "enable javascript and cookies",
    "captcha",
    "access denied",
]


def run_probe() -> None:
    print("Avvio test con curl_cffi (Chrome TLS)...\n")
    for name, url in TARGETS:
        try:
            resp = cf_requests.get(url, impersonate="chrome", timeout=15)
            body_low = resp.text[:4000].lower()
            blocked = any(marker in body_low for marker in BLOCK_MARKERS)
            if resp.status_code != 200 or blocked:
                status = "BLOCCATO"
            else:
                status = "OK"
            print(f"{name:18} | HTTP {resp.status_code} | {status:8} | len={len(resp.text)}")
        except Exception as exc:
            print(f"{name:18} | ERRORE: {exc}")


if __name__ == "__main__":
    run_probe()