import re
import time
import requests
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urlparse


INPUT_CSV = "poppi_list.csv"
OUTPUT_CSV = "poppi_full.csv"


def clean_text(text):
    if text is None:
        return ""
    return " ".join(str(text).split())


def cents_to_price(value):
    """
    Shopify price is often stored in cents.
    1995 -> $19.95
    """
    if value is None:
        return ""
    try:
        value = int(value)
        if value == 0:
            return ""
        return f"${value / 100:.2f}"
    except Exception:
        return ""


def get_shopify_product_js_url(product_url):
    parsed = urlparse(product_url)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}.js"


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


def extract_poppi_ingredients(full_text):
    """
    Poppi product pages usually have:
    Ingredients: ... Contains X% Juice FAQ ...
    """
    text = clean_text(full_text)

    ingredients = extract_between(
        text,
        "Ingredients:",
        ["FAQ", "Taste The Obsession", "Here's What Customers Are Saying"]
    )

    return ingredients


def extract_poppi_nutrition_facts(full_text):
    """
    Poppi product pages usually have nutrition facts before 'Ingredients:'.
    There is no literal 'Nutrition Facts' label, so we capture from Serving Size to Ingredients.
    """
    text = clean_text(full_text)

    nutrition = extract_between(
        text,
        "Serving Size",
        ["Ingredients:"]
    )

    return nutrition


def scrape_one_poppi_product(product_url):
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    name = ""
    number_of_photos = ""
    price = ""
    discounted_price = ""
    ingredients = ""
    nutrition_facts = ""

    # 1. Shopify product JSON: title, price, images
    try:
        js_url = get_shopify_product_js_url(product_url)
        js_response = requests.get(js_url, headers=headers, timeout=20)
        js_response.raise_for_status()
        product_json = js_response.json()

        name = clean_text(product_json.get("title"))
        number_of_photos = len(product_json.get("images", []))

        price = cents_to_price(product_json.get("price"))
        discounted_price = cents_to_price(product_json.get("compare_at_price"))

        variants = product_json.get("variants", [])
        if variants:
            first_variant = variants[0]

            if not price:
                price = cents_to_price(first_variant.get("price"))

            if not discounted_price:
                discounted_price = cents_to_price(first_variant.get("compare_at_price"))

    except Exception as e:
        print(f"JSON scrape failed for {product_url}")
        print("Error type:", type(e).__name__)
        print("Error message:", repr(e))

    # 2. HTML: ingredients and nutrition facts
    try:
        html_response = requests.get(product_url, headers=headers, timeout=20)
        html_response.raise_for_status()

        soup = BeautifulSoup(html_response.text, "html.parser")
        full_text = soup.get_text(" ")

        ingredients = extract_poppi_ingredients(full_text)
        nutrition_facts = extract_poppi_nutrition_facts(full_text)

    except Exception as e:
        print(f"HTML scrape failed for {product_url}")
        print("Error type:", type(e).__name__)
        print("Error message:", repr(e))

    return {
        "name_from_product_page": name,
        "price_from_product_page": price,
        "discounted_price_from_product_page": discounted_price,
        "number of photos": number_of_photos,
        "flavor": name,
        "ingredients": ingredients,
        "nutrition facts": nutrition_facts
    }


def main():
    df = pd.read_csv(INPUT_CSV)

    product_details = []

    for idx, row in df.iterrows():
        product_url = row["URL"]
        print(f"Scraping {idx + 1}/{len(df)}: {product_url}")

        detail = scrape_one_poppi_product(product_url)
        product_details.append(detail)

        time.sleep(0.5)

    details_df = pd.DataFrame(product_details)

    df["price"] = df["price"].fillna("")
    df["discounted price"] = df["discounted price"].fillna("")

    df["price"] = df.apply(
        lambda r: r["price"] if r["price"] else details_df.loc[r.name, "price_from_product_page"],
        axis=1
    )

    df["discounted price"] = df.apply(
        lambda r: r["discounted price"] if r["discounted price"] else details_df.loc[r.name, "discounted_price_from_product_page"],
        axis=1
    )

    df["number of photos"] = details_df["number of photos"]
    df["flavor"] = details_df["flavor"]
    df["ingredients"] = details_df["ingredients"]
    df["nutrition facts"] = details_df["nutrition facts"]

    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")

    print("\nSaved to", OUTPUT_CSV)
    print(df)


if __name__ == "__main__":
    main()