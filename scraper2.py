from playwright.sync_api import sync_playwright
import json
import re
import os

FILE = "products.json"

categories = [
    "https://muffataosupermercado.instabuy.com.br/cat/Frutas-Legumes-e-Verduras",
    "https://muffataosupermercado.instabuy.com.br/cat/Acougue-Aves-e-Peixaria",
    "https://muffataosupermercado.instabuy.com.br/cat/Bebidas",
    "https://muffataosupermercado.instabuy.com.br/cat/Mercearia",
    "https://muffataosupermercado.instabuy.com.br/cat/Laticinios",
    "https://muffataosupermercado.instabuy.com.br/cat/Alimentos-Basicos",
    "https://muffataosupermercado.instabuy.com.br/cat/Bebidas-Nao-Alcoolicas",
    "https://muffataosupermercado.instabuy.com.br/cat/Matinais",
    "https://muffataosupermercado.instabuy.com.br/cat/Frios",
    "https://muffataosupermercado.instabuy.com.br/cat/Padaria"
]

if os.path.exists(FILE):
    with open(FILE, "r", encoding="utf-8") as f:
        try:
            existing = json.load(f)
        except Exception:
            existing = []
else:
    existing = []

existing = [p for p in existing if p.get("store") != "Muffatao"]

products = []
seen = set()

ignore_words = [
    "ver todos", "ofertas", "categorias",
    "buscar", "menu", "carrinho", "adicionar", "entrar"
]

def normalize(text):
    return re.sub(r"\s+", " ", text.lower().strip())

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    for url in categories:
        print("Scraping:", url)
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(3000)

            for _ in range(8):
                page.mouse.wheel(0, 10000)
                page.wait_for_timeout(600)

            text = page.inner_text("body")
            lines = [l.strip() for l in text.split("\n") if l.strip()]

            current_name = None

            for line in lines:
                lower = line.lower()

                if any(word in lower for word in ignore_words):
                    continue

                if "R$" in line and current_name:
                    match = re.search(r"R\$\s*([0-9]+[.,][0-9]{2})", line)
                    if match:
                        price = float(match.group(1).replace(",", "."))
                        key = (normalize(current_name), round(price, 2), "muffatao")
                        if key not in seen:
                            seen.add(key)
                            products.append({
                                "store": "Muffatao",
                                "name": re.sub(r"\s+", " ", current_name).strip(),
                                "price": price
                            })
                        current_name = None
                else:
                    if len(line) > 5 and "R$" not in line:
                        current_name = line
        except Exception as e:
            print(f"⚠️ Erro em {url}: {e}")

    browser.close()

final_products = existing + products

with open(FILE, "w", encoding="utf-8") as f:
    json.dump(final_products, f, ensure_ascii=False, indent=2)

print(f"✅ Saved {len(products)} Muffatao products (total: {len(final_products)})")
