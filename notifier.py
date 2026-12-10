import requests
from config import TELEGRAM_CHAT_ID, TELEGRAM_TOKEN
from models import Listing


def send_message(text: str) -> None:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        raise RuntimeError("TELEGRAM_TOKEN o TELEGRAM_CHAT_ID non configurati.")

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "disable_web_page_preview": False,
    }
    resp = requests.post(url, json=payload, timeout=15)
    resp.raise_for_status()


def notify_listing(item: Listing) -> None:
    msg = (
        f"[RAM ALERT - {item.source}]\n"
        f"Prezzo: {item.price:.2f} EUR\n"
        f"Titolo: {item.title}\n"
        f"Query: {item.query}\n"
        f"Link: {item.url}"
    )
    send_message(msg)