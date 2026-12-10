import requests
from config import HTTP_HEADERS

TARGETS = [
    ("Subito API", "https://hades.subito.it/v1/search/items?q=corsair+vengeance&t=s&c=11&lim=5"),
    ("Trovaprezzi", "https://www.trovaprezzi.it/prezzo_ram_cmw32gx4m2e3200c16w.aspx"),
    ("Geizhals EU", "https://geizhals.eu/?fs=CMW32GX4M2E3200C16W"),
    ("Idealo IT", "https://www.idealo.it/risultati.html?q=CMW32GX4M2E3200C16W"),
    ("LDLC IT", "https://www.ldlc.com/it-it/cerca/CMW32GX4M2E3200C16W/"),
    ("BPM-Power", "https://www.bpm-power.com/it/ricerca?k=CMW32GX4M2E3200C16W"),
    ("Drako", "https://www.drako.it/drako_catalog/advanced_search_result.php?keywords=CMW32GX4M2E3200C16W"),
    ("AK Informatica", "https://shop.akinformatica.it/?s=CMW32GX4M2E3200C16W&post_type=product"),
    ("PcComponentes IT", "https://www.pccomponentes.it/cercare/?query=CMW32GX4M2E3200C16W"),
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
    print("Avvio test raggiungibilita siti da GitHub Actions...\n")
    for name, url in TARGETS:
        try:
            resp = requests.get(url, headers=HTTP_HEADERS, timeout=15)
            body_low = resp.text[:4000].lower()
            blocked = any(marker in body_low for marker in BLOCK_MARKERS)
            cf_header = resp.headers.get("cf-mitigated", "")
            status_note = "BLOCCATO (anti-bot)" if (blocked or cf_header) else "OK"
            print(f"{name:18} | HTTP {resp.status_code} | {status_note} | len={len(resp.text)}")
        except Exception as exc:
            print(f"{name:18} | ERRORE: {exc}")


if __name__ == "__main__":
    run_probe()