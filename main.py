import json
import os
from config import STATE_FILE
from notifier import notify_listing, send_message

from providers import caseking, corsair, drako, ebay, esseshop, galaxus, ldlc, ollo, subito

PROVIDERS = [
    ("Subito.it", subito.fetch_listings),
    ("eBay.it", ebay.fetch_listings),
    ("Corsair IT", corsair.fetch_listings),
    ("LDLC IT", ldlc.fetch_listings),
    ("Drako.it", drako.fetch_listings),
    ("Caseking DE", caseking.fetch_listings),
    ("Galaxus IT", galaxus.fetch_listings),
    ("Ollo Store", ollo.fetch_listings),
    ("Esseshop", esseshop.fetch_listings),
]


def load_seen() -> set[str]:
    if not STATE_FILE.exists():
        return set()
    try:
        return set(json.loads(STATE_FILE.read_text(encoding="utf-8")))
    except json.JSONDecodeError:
        return set()


def save_seen(seen: set[str]) -> None:
    STATE_FILE.write_text(json.dumps(sorted(seen), indent=2) + "\n", encoding="utf-8")


def main() -> None:
    if os.getenv("SEND_TEST", "").lower() == "true":
        send_message("[RamWatcher] Test riuscito: GitHub Actions connesso a Telegram.")

    seen = load_seen()
    new_count = 0

    for name, fetcher in PROVIDERS:
        print(f"--- Controllo {name} ---")
        try:
            items = fetcher()
        except Exception as exc:
            print(f"[{name}] Errore critico: {exc}")
            continue

        valid_items = [item for item in items if item.is_valid()]
        print(f"[{name}] Trovati {len(items)} totali, {len(valid_items)} validi.")

        for item in valid_items:
            if item.uid in seen:
                continue
            notify_listing(item)
            seen.add(item.uid)
            new_count += 1

    if new_count > 0:
        save_seen(seen)

    print(f"Completato. Nuovi alert inviati: {new_count}")


if __name__ == "__main__":
    main()