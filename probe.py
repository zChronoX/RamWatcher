import re
from bs4 import BeautifulSoup
from curl_cffi import requests as cf_requests


def _inspect_forms(soup: BeautifulSoup) -> list[tuple[str, list[str]]]:
    found = []
    for f in soup.select("form"):
        action = f.get("action", "")
        inputs = [i.get("name", "") for i in f.select("input") if i.get("name")]
        if action or inputs:
            found.append((action, inputs[:5]))
    return found[:4]


def check_caseking() -> None:
    print("=== CASEKING DE ===")
    for q in ["CMW32GX4M2E3200C16W", "corsair vengeance rgb pro"]:
        try:
            resp = cf_requests.get(
                "https://www.caseking.de/search",
                params={"q": q},
                impersonate="chrome",
                timeout=20,
            )
            soup = BeautifulSoup(resp.text, "html.parser")
            matches = []
            for a in soup.select("a[href]"):
                href = a.get("href", "")
                text = a.get_text(" ", strip=True)
                if "/mecs-" in href.lower() or ("vengeance" in text.lower() and len(text) > 15):
                    parent = a.find_parent(["div", "article", "li"])
                    p_cls = " ".join(parent.get("class", [])) if parent else ""
                    matches.append((text[:60], href[:60], p_cls[:35]))
            print(f"Query '{q}': HTTP {resp.status_code} | len={len(resp.text)} | match={len(matches)}")
            for t, h, c in matches[:3]:
                print(f"  -> {t} | {h} | cls='{c}'")
        except Exception as exc:
            print(f"Query '{q}': ERRORE {exc}")


def check_ollo() -> None:
    print("\n=== OLLO STORE ===")
    url = "https://www.ollo.it/memoria-ram-corsair/b_206/c_189"
    try:
        resp = cf_requests.get(url, impersonate="chrome", timeout=20)
        soup = BeautifulSoup(resp.text, "html.parser")
        ddr4_links = [
            (a.get_text(" ", strip=True)[:30], a.get("href", ""))
            for a in soup.select("a[href]")
            if "ddr4" in a.get("href", "").lower() or "ddr4" in a.get_text(" ", strip=True).lower()
        ]
        print(f"Catalogo: HTTP {resp.status_code} | forms={_inspect_forms(soup)}")
        print(f"  DDR4 links ({len(ddr4_links)}): {ddr4_links[:4]}")
    except Exception as exc:
        print(f"ERRORE: {exc}")


def check_esseshop() -> None:
    print("\n=== ESSESHOP ===")
    url = "https://www.esseshop.it/componenti-hardware-memorie-c-244-514.html"
    try:
        resp = cf_requests.get(url, impersonate="chrome", timeout=20)
        soup = BeautifulSoup(resp.text, "html.parser")
        df_hash = re.findall(r"hashid['\"]?\s*[:=]\s*['\"]([a-f0-9]+)['\"]", resp.text, re.IGNORECASE)
        df_zone = re.findall(r"zone['\"]?\s*[:=]\s*['\"]([a-z0-9-]+)['\"]", resp.text, re.IGNORECASE)
        subcats = [
            (a.get_text(" ", strip=True)[:30], a.get("href", ""))
            for a in soup.select("a[href]")
            if "-c-" in a.get("href", "") and any(k in a.get_text(" ", strip=True).lower() for k in ("ddr4", "ram", "memori"))
        ]
        print(f"Catalogo: HTTP {resp.status_code} | forms={_inspect_forms(soup)}")
        print(f"  Doofinder hashid={df_hash[:2]} zone={df_zone[:2]}")
        print(f"  Subcat ({len(subcats)}): {subcats[:4]}")
    except Exception as exc:
        print(f"ERRORE: {exc}")


def check_vinted_html() -> None:
    print("\n=== VINTED IT (HTML CATALOG) ===")
    try:
        s = cf_requests.Session(impersonate="chrome")
        h = s.get("https://www.vinted.it/", timeout=15)
        cat_url = (
            "https://www.vinted.it/catalog"
            "?search_text=corsair+vengeance+rgb+pro+32gb&price_to=200&currency=EUR&order=newest_first"
        )
        r = s.get(cat_url, timeout=15)
        item_urls = list(dict.fromkeys(re.findall(r"/items/\d+[^\"'<\s]*", r.text)))
        blocked = "just a moment" in r.text[:4000].lower() or "datadome" in r.text[:4000].lower()
        print(f"home={h.status_code} | catalog={r.status_code} | len={len(r.text)} | blocked={blocked} | items={len(item_urls)}")
        for u in item_urls[:3]:
            print(f"  -> {u[:75]}")
    except Exception as exc:
        print(f"ERRORE: {exc}")


def run_probe() -> None:
    check_caseking()
    check_ollo()
    check_esseshop()
    check_vinted_html()


if __name__ == "__main__":
    run_probe()