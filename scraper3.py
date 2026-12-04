from playwright.sync_api import sync_playwright
import re
import json
import os

FILE = "products.json"

if os.path.exists(FILE):
    with open(FILE, "r", encoding="utf-8") as f:
        try:
            existing = json.load(f)
        except Exception:
            existing = []
else:
    existing = []

existing = [p for p in existing if p.get("store") != "Festval"]

seen = set()
new_products = []

def normalize(text):
    return re.sub(r"\s+", " ", text.lower().strip())

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    page.goto("https://superfestval.com.br", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(2000)

    try:
        page.click("text=Cascavel", timeout=2000)
    except Exception:
        pass

    page.wait_for_timeout(1500)

    try:
        page.click("text=Ofertas", timeout=2000)
    except Exception:
        pass

    page.wait_for_timeout(2000)

    for _ in range(8):
        page.mouse.wheel(0, 10000)
        page.wait_for_timeout(600)

    cards = page.locator("*:has-text('R$')")
    count = cards.count()

    for i in range(count):
        try:
            text = cards.nth(i).inner_text().strip()

            if "CATEGORIAS" in text.upper():
                continue

            lines = [l.strip() for l in text.split("\n") if l.strip()]

            name = None
            price = None

            for line in lines:
                if "R$" in line:
                    match = re.search(r"R\$\s*([0-9]+[.,][0-9]{2})", line)
                    if match:
                        price = float(match.group(1).replace(",", "."))
                else:
                    if len(line) > 5 and not name:
                        name = line

            if name and price:
                key = (normalize(name), round(price, 2), "festval")
                if key in seen:
                    continue
                seen.add(key)

                new_products.append({
                    "store": "Festval",
                    "name": re.sub(r"\s+", " ", name).strip(),
                    "price": price
                })
        except Exception:
            pass

    browser.close()

final_products = existing + new_products

with open(FILE, "w", encoding="utf-8") as f:
    json.dump(final_products, f, ensure_ascii=False, indent=2)

print(f"✅ Saved {len(new_products)} Festval products (total: {len(final_products)})")
