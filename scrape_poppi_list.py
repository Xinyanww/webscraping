import re
import requests
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin


LIST_URL = "https://drinkpoppi.com/collections/drinks"
BASE_URL = "https://drinkpoppi.com"


def clean_text(text):
    if text is None:
        return ""
    return " ".join(text.split())


def get_parent_class_chain(tag, max_levels=10):
    chain = []
    parent = tag

    for _ in range(max_levels):
        if parent is None:
            break

        tag_name = parent.name
        class_list = parent.get("class") or []
        class_text = " ".join(class_list)
        chain.append(f"{tag_name} {class_text}")
        parent = parent.parent

    return " | ".join(chain)


def extract_prices(text):
    prices = re.findall(r"\$\s?\d+(?:\.\d{2})?", text)

    if len(prices) == 0:
        return "", ""

    if len(prices) == 1:
        return prices[0].replace(" ", ""), ""

    return prices[0].replace(" ", ""), prices[1].replace(" ", "")


def is_main_collection_product_link(link, class_chain):
    text = clean_text(link.get_text())
    href = link.get("href", "")

    if "/products/" not in href:
        return False

    # Each card has an image link with empty text and a name link with product name.
    # We keep only the name link.
    if not text:
        return False

    lower_chain = class_chain.lower()

    # Keep only product links inside the main collection section.
    if "collection-section" not in lower_chain:
        return False

    if "main" not in lower_chain:
        return False

    # Exclude header/navigation links.
    exclude_keywords = [
        "header",
        "navigation-group",
        "nav-wrap",
        "nav-dropdown",
        "shopify-section-group-header-group",
    ]

    if any(keyword in lower_chain for keyword in exclude_keywords):
        return False

    return True


def scrape_poppi_list_page():
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(LIST_URL, headers=headers, timeout=20)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    links = soup.find_all("a", href=True)

    rows = []
    seen_urls = set()

    for link in links:
        href = link.get("href", "")
        text = clean_text(link.get_text())
        class_chain = get_parent_class_chain(link)

        if not is_main_collection_product_link(link, class_chain):
            continue

        product_url = urljoin(BASE_URL, href)

        if product_url in seen_urls:
            continue

        seen_urls.add(product_url)

        product_card = link.find_parent("article", class_=lambda c: c and "card-wrapper" in c)
        card_text = clean_text(product_card.get_text(" ")) if product_card else text

        price, discounted_price = extract_prices(card_text)

        rows.append({
            "URL": product_url,
            "list/product page": "list+product",
            "product name": text,
            "price": price,
            "discounted price": discounted_price,
            "position": len(rows) + 1,
            "number of photos": "",
            "flavor": "",
            "ingredients": "",
            "nutrition facts": ""
        })

        if len(rows) >= 10:
            break

    return rows


if __name__ == "__main__":
    rows = scrape_poppi_list_page()

    df = pd.DataFrame(rows)
    print(df)

    df.to_csv("poppi_list.csv", index=False, encoding="utf-8-sig")
    print("\nSaved to poppi_list.csv")