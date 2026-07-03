import re
import requests
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin


LIST_URL = "https://drinkolipop.com/?srsltid=AfmBOopuvIIZsTR44Pp8FsU2dEIrn3jBeRAJ4nSR-RUDZ1r_9eGjjPFn"
BASE_URL = "https://drinkolipop.com"


def clean_text(text):
    if text is None:
        return ""
    return " ".join(text.split())


def get_parent_class_chain(tag, max_levels=10):
    """
    Collect parent tag/class information for a given tag.
    This helps us identify whether a product link is inside the main product section.
    """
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


def is_main_product_link(link, class_chain):
    """
    Keep links that are inside:
    main-content -> section-flavours-slider -> product-card

    Exclude:
    - navigation dropdown links
    - Shop Now button links
    - empty text links
    """
    text = clean_text(link.get_text())
    href = link.get("href", "")

    if "/products/" not in href:
        return False

    if not text:
        return False

    if text.lower() == "shop now":
        return False

    lower_chain = class_chain.lower()

    required_keywords = [
        "main-content",
        "section-flavours-slider",
        "product-card",
    ]

    return all(keyword in lower_chain for keyword in required_keywords)


def extract_prices_from_text(text):
    """
    Try to extract price strings from product card text.
    If no price appears on the list page, return blanks.
    """
    prices = re.findall(r"\$\s?\d+(?:\.\d{2})?", text)

    if len(prices) == 0:
        return "", ""

    if len(prices) == 1:
        return prices[0].replace(" ", ""), ""

    return prices[0].replace(" ", ""), prices[1].replace(" ", "")


def scrape_olipop_list_page():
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

        if not is_main_product_link(link, class_chain):
            continue

        product_url = urljoin(BASE_URL, href)

        # Avoid duplicates. Same product can appear more than once.
        if product_url in seen_urls:
            continue

        seen_urls.add(product_url)

        # The product card is usually a parent div with class product-card.
        product_card = link.find_parent("div", class_=lambda c: c and "product-card" in c)
        card_text = clean_text(product_card.get_text(" ")) if product_card else text

        price, discounted_price = extract_prices_from_text(card_text)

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
    rows = scrape_olipop_list_page()

    df = pd.DataFrame(rows)
    print(df)

    df.to_csv("olipop_list.csv", index=False, encoding="utf-8-sig")
    print("\nSaved to olipop_list.csv")