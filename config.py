import os
from pathlib import Path

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

EBAY_CLIENT_ID = os.getenv("EBAY_CLIENT_ID", "")
EBAY_CLIENT_SECRET = os.getenv("EBAY_CLIENT_SECRET", "")

MAX_PRICE = 230.0
MIN_PRICE = 70.0
STATE_FILE = Path("seen.json")

# SKU esatti: Corsair Vengeance RGB PRO (CMW) 32GB (2x16GB) White (W)
TARGET_SKUS = [
    "CMW32GX4M2E3200C16W",
    "CMW32GX4M2C3200C16W",
    "CMW32GX4M2D3600C18W",
    "CMW32GX4M2Z3600C18W",
]

# Query testuali per siti dell'usato dove lo SKU spesso manca
GENERIC_QUERIES = [
    "corsair vengeance rgb pro",
]

EXCLUDE_WORDS = [
    "ddr5",
    "pro sl",
    "cmh",
    "lpx",
    "rgb rs",
    "rgb rt",
    "dominator",
    "light enhancement",
    "dummy",
    "finte",
    "vuote",
    "solo led",
    "2x8",
    "4x8",
    "4 banchi",
    "4 moduli",
    "16gb",
    "16 gb",
    "16go",
    "16 go",
    "nero",
    "nere",
    "black",
    "sodimm",
    "notebook",
    "pc gaming",
    "pc da gaming",
    "blocco",
    "scheda video",
    "alimentatore",
]

WHITE_WORDS = ["bianc", "white"]
SIZE_32_WORDS = ["32gb", "32 gb", "32go", "32 go", "2x16"]

WHITE_WORDS = ["bianc", "white"]
SIZE_32_WORDS = ["32gb", "32 gb", "2x16", "2 x 16"]

HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "it-IT,it;q=0.9,en-US;q=0.8,en;q=0.7",
}