import re
from dataclasses import dataclass
from config import EXCLUDE_WORDS, MAX_PRICE, MIN_PRICE, SIZE_32_WORDS, WHITE_WORDS


def _normalize_text(text: str) -> str:
    lowered = text.lower()
    # Unifica formati tipo "4 x 8", "4x 8", "4×8" -> "4x8"
    return re.sub(r"(\d)\s*[x\u00d7]\s*(\d)", r"\1x\2", lowered)


@dataclass
class Listing:
    uid: str
    source: str
    title: str
    price: float
    url: str
    query: str
    description: str = ""
    is_sku_match: bool = False

    def is_valid(self) -> bool:
        if not (MIN_PRICE <= self.price <= MAX_PRICE):
            return False

        text = _normalize_text(f"{self.title} {self.description}")
        if any(bad in text for bad in EXCLUDE_WORDS):
            return False

        if self.is_sku_match:
            return True

        has_model = "vengeance" in text and "rgb" in text and "pro" in text
        has_size = any(w in text for w in SIZE_32_WORDS)
        has_color = any(w in text for w in WHITE_WORDS)
        return has_model and has_size and has_color