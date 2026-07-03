import re
import requests
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin


LIST_URL = "https://www.coca-cola.com/us/en/brands/simply/products/pop#shop"
PRODUCT_URL = "https://www.coca-cola.com/us/en/brands/simply/products/pop"
BASE_URL = "https://www.coca-cola.com"
OUTPUT_CSV = "coke_full.csv"


PRODUCTS = [
    {
        "id": "simply-pop-raspberry",
        "product name": "Simply® Pop Raspberry Prebiotic Soda",
        "flavor": "Raspberry",
    },
    {
        "id": "simply-pop-strawberry",
        "product name": "Simply® Pop Strawberry Prebiotic Soda",
        "flavor": "Strawberry",
    },
    {
        "id": "simply-pop-pineapple-mango",
        "product name": "Simply® Pop Pineapple Mango Prebiotic Soda",
        "flavor": "Pineapple Mango",
    },
    {
        "id": "simply-pop-fruit-punch",
        "product name": "Simply® Pop Fruit Punch Prebiotic Soda",
        "flavor": "Fruit Punch",
    },
    {
        "id": "simply-pop-citrus-punch",
        "product name": "Simply® Pop Citrus Punch Prebiotic Soda",
        "flavor": "Citrus Punch",
    },
]


def clean_text(text):
    if text is None:
        return ""
    text = str(text)
    # Fix mojibake seen in requests output, e.g. SimplyÂ®
    text = text.replace("Â®", "®").replace("â", "’").replace("â", "–")
    return " ".join(text.split())


def extract_between(text, start_keyword, end_keywords):
    lower_text = text.lower()
    start_idx = lower_text.find(start_keyword.lower())

    if start_idx == -1:
        return ""

    best_end = len(text)

    for end_keyword in end_keywords:
        end_idx = lower_text.find(end_keyword.lower(), start_idx + len(start_keyword))
        if end_idx != -1 and end_idx < best_end:
            best_end = end_idx

    return clean_text(text[start_idx:best_end])


def find_product_container(soup, product_id):
    container = soup.find(id=product_id)
    if container is None:
        return None
    return container


def extract_nutrition_facts(block_text):
    return extract_between(
        block_text,
        "Nutrition Facts",
        ["INGREDIENTS", "Shop Now"]
    )


def extract_ingredients(block_text):
    """
    Coca-Cola blocks contain lowercase descriptive 'ingredients' before the real ingredient list.
    The real list starts with uppercase 'INGREDIENTS' followed by 'CARBONATED WATER...'.
    """
    text = clean_text(block_text)

    pattern = re.search(
        r"INGREDIENTS\s+(.*?)(?=Not a significant source|Shop Now|Simply® Pop|$)",
        text,
        flags=re.DOTALL
    )

    if pattern:
        return clean_text("INGREDIENTS " + pattern.group(1))

    return ""


def count_product_photos(soup, product):
    """
    Coca-Cola page has product images in HTML. Count images whose alt/src match the flavor/product block.
    This is approximate but reproducible.
    """
    flavor_terms = product["flavor"].lower().split()
    product_id = product["id"].lower()

    count = 0

    for img in soup.find_all("img"):
        src = clean_text(img.get("src") or img.get("data-src") or "")
        alt = clean_text(img.get("alt") or "")

        combined = (src + " " + alt).lower()

        if "simply" not in combined and "pop" not in combined:
            continue

        if all(term in combined for term in flavor_terms):
            count += 1
            continue

        # For raspberry, the src uses raspberrysoda.
        if product["flavor"].lower() == "raspberry" and "raspberry" in combined:
            count += 1

    return count


def scrape_coke_full():
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(PRODUCT_URL, headers=headers, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    rows = []

    for position, product in enumerate(PRODUCTS, start=1):
        container = find_product_container(soup, product["id"])

        if container is None:
            block_text = ""
        else:
            block_text = clean_text(container.get_text(" "))

        nutrition_facts = extract_nutrition_facts(block_text)
        ingredients = extract_ingredients(block_text)
        number_of_photos = count_product_photos(soup, product)

        rows.append({
            "URL": PRODUCT_URL,
            "list/product page": "list+product",
            "product name": product["product name"],
            "price": "",
            "discounted price": "",
            "position": position,
            "number of photos": number_of_photos,
            "flavor": product["flavor"],
            "ingredients": ingredients,
            "nutrition facts": nutrition_facts,
        })

    return rows


if __name__ == "__main__":
    rows = scrape_coke_full()

    df = pd.DataFrame(rows)
    print(df)

    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
    print("\nSaved to", OUTPUT_CSV)