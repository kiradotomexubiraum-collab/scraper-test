from playwright.sync_api import sync_playwright
import json
import re
import os

FILE = "products.json"
URL = "https://irani.delivery/pacaembu/ofertas-clube"

if os.path.exists(FILE):
    with open(FILE, "r", encoding="utf-8") as f:
        try:
            existing = json.load(f)
        except Exception:
            existing = []
else:
    existing = []

existing = [p for p in existing if p.get("store") != "Irani"]

products = []
seen = set()

def normalize(text):
    return re.sub(r"\s+", " ", text.lower().strip())

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4000)

    for _ in range(8):
        page.mouse.wheel(0, 10000)
        page.wait_for_timeout(600)

    text = page.inner_text("body")
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    current_name = None
    price_found = False

    ignore_terms = ("off", "add", "adicionar", "ofertas", "carrinho", "entrar", "buscar")

    for line in lines:
        lower = line.lower()

        if "R$" in line and current_name and not price_found:
            match = re.search(r"R\$\s*([0-9]+[.,][0-9]{2})", line)
            if match:
                price = float(match.group(1).replace(",", "."))
                key = (normalize(current_name), round(price, 2), "irani")
                if key not in seen:
                    seen.add(key)
                    products.append({
                        "store": "Irani",
                        "name": re.sub(r"\s+", " ", current_name).strip(),
                        "price": price
                    })
                price_found = True

        elif (
            len(line) > 3
            and "R$" not in line
            and not any(term in lower for term in ignore_terms)
        ):
            current_name = line
            price_found = False

    browser.close()

final_products = existing + products

with open(FILE, "w", encoding="utf-8") as f:
    json.dump(final_products, f, ensure_ascii=False, indent=2)

print(f"✅ Saved {len(products)} Irani products (total: {len(final_products)})")
