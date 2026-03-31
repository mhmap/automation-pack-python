"""
═══════════════════════════════════════════════════════════
  WEB SCRAPER UNIVERSAL
  Extrai dados de qualquer site para CSV/JSON/Excel
═══════════════════════════════════════════════════════════

  INSTALAÇÃO:
    pip install requests beautifulsoup4 pandas openpyxl

  UTILIZAÇÃO:
    python scraper.py
"""

import requests
import csv
import json
import time
import random
from datetime import datetime
from bs4 import BeautifulSoup


# ─── CONFIGURAÇÃO ────────────────────────────────────────
CONFIG = {
    "url":           "https://exemplo.com/produtos",   # URL a fazer scraping
    "output_format": "csv",                            # "csv", "json" ou "excel"
    "output_file":   "resultados",                     # nome do ficheiro (sem extensão)
    "delay_min":     1.0,                              # espera mínima entre pedidos (segundos)
    "delay_max":     3.0,                              # espera máxima entre pedidos (segundos)
    "max_pages":     10,                               # número máximo de páginas
    "selector_items": "div.product-card",              # CSS selector para cada item
    "fields": {                                        # campo: CSS selector dentro do item
        "titulo":   "h2.title",
        "preco":    "span.price",
        "descricao":"p.description",
        "link":     "a[href]",                         # atributo href
    }
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pt-PT,pt;q=0.9,en;q=0.8",
}
# ─────────────────────────────────────────────────────────


def get_page(url: str) -> BeautifulSoup | None:
    """Faz pedido HTTP e retorna objeto BeautifulSoup."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")
    except requests.RequestException as e:
        print(f"  ✗ Erro ao aceder a {url}: {e}")
        return None


def extract_field(element, selector: str) -> str:
    """Extrai texto ou atributo de um elemento HTML."""
    if not selector:
        return ""
    # Se o selector termina com [attr], extrai o atributo
    if selector.endswith("]") and "[" in selector:
        css, attr = selector.rsplit("[", 1)
        attr = attr.rstrip("]")
        found = element.select_one(css.strip()) if css.strip() else element
        return found.get(attr, "").strip() if found else ""
    # Caso contrário, extrai o texto
    found = element.select_one(selector)
    return found.get_text(strip=True) if found else ""


def scrape_page(soup: BeautifulSoup) -> list[dict]:
    """Extrai todos os items de uma página."""
    items = soup.select(CONFIG["selector_items"])
    results = []
    for item in items:
        row = {field: extract_field(item, sel)
               for field, sel in CONFIG["fields"].items()}
        row["extraido_em"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        results.append(row)
    return results


def get_next_page(soup: BeautifulSoup, current_url: str) -> str | None:
    """Tenta encontrar o link para a próxima página."""
    next_link = soup.select_one("a[rel='next'], a.next, .pagination .next a")
    if next_link and next_link.get("href"):
        href = next_link["href"]
        if href.startswith("http"):
            return href
        from urllib.parse import urljoin
        return urljoin(current_url, href)
    return None


def save_csv(data: list[dict], filename: str):
    filepath = f"{filename}.csv"
    if not data:
        print("  ✗ Sem dados para guardar.")
        return
    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    print(f"  ✓ CSV guardado: {filepath}")


def save_json(data: list[dict], filename: str):
    filepath = f"{filename}.json"
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"  ✓ JSON guardado: {filepath}")


def save_excel(data: list[dict], filename: str):
    try:
        import pandas as pd
        filepath = f"{filename}.xlsx"
        df = pd.DataFrame(data)
        df.to_excel(filepath, index=False)
        print(f"  ✓ Excel guardado: {filepath}")
    except ImportError:
        print("  ✗ Para Excel instala: pip install pandas openpyxl")


def main():
    print("\n═══════════════════════════════════════")
    print("  WEB SCRAPER UNIVERSAL")
    print("═══════════════════════════════════════\n")

    all_data = []
    url = CONFIG["url"]
    page = 1

    while url and page <= CONFIG["max_pages"]:
        print(f"  → Página {page}: {url}")
        soup = get_page(url)
        if not soup:
            break

        page_data = scrape_page(soup)
        all_data.extend(page_data)
        print(f"    {len(page_data)} items extraídos  (total: {len(all_data)})")

        url = get_next_page(soup, url)
        page += 1

        if url:
            delay = random.uniform(CONFIG["delay_min"], CONFIG["delay_max"])
            time.sleep(delay)

    print(f"\n  Total: {len(all_data)} registos extraídos\n")

    fmt = CONFIG["output_format"].lower()
    fname = CONFIG["output_file"]
    if fmt == "csv":
        save_csv(all_data, fname)
    elif fmt == "json":
        save_json(all_data, fname)
    elif fmt == "excel":
        save_excel(all_data, fname)
    else:
        save_csv(all_data, fname)

    print("\n  Concluído! ✓\n")


if __name__ == "__main__":
    main()
