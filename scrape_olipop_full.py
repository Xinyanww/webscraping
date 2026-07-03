import re
import time
import requests
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urlparse


INPUT_CSV = "olipop_list.csv"
OUTPUT_CSV = "olipop_full.csv"


def clean_text(text):
    if text is None:
        return ""
    return " ".join(str(text).split())


def cents_to_price(value):
    """
    Shopify price is often stored in cents.
    3599 -> $35.99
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
    """
    Extract text from start_keyword until the first matching end keyword.
    """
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


def extract_olipop_visible_prices(full_text):
    """
    Extract visible sale price from OLIPOP product page.

    Example text:
    One Time 25% Off One-time price $26.99 Old price $35.99

    Returns:
    price = $35.99
    discounted_price = $26.99
    """
    text = clean_text(full_text)

    patterns = [
        # Current OLIPOP page format
        r"One Time\s+25%\s+Off\s+One-time price\s+(\$\s?\d+(?:\.\d{2})?)\s+Old price\s+(\$\s?\d+(?:\.\d{2})?)",

        # Current OLIPOP page sometimes includes an em dash
        r"One Time\s+—\s+25%\s+Off\s+One-time price\s+(\$\s?\d+(?:\.\d{2})?)\s+Old price\s+(\$\s?\d+(?:\.\d{2})?)",

        # More flexible fallback
        r"One-time price\s+(\$\s?\d+(?:\.\d{2})?)\s+Old price\s+(\$\s?\d+(?:\.\d{2})?)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            discounted_price = match.group(1).replace(" ", "")
            regular_price = match.group(2).replace(" ", "")
            return regular_price, discounted_price

    return "", ""


def extract_ingredients(full_text):
    """
    For OLIPOP, ingredients often appear shortly before Nutrition Facts.
    We try to capture from 'Ingredients' to 'Nutrition Facts'.
    If the page has menu noise before the real ingredients, fallback to the last useful segment.
    """
    text = clean_text(full_text)

    # Primary attempt: Ingredients ... Nutrition Facts
    segment = extract_between(
        text,
        "Ingredients",
        ["Nutrition Facts", "You're Going to Love These", "Sign up"]
    )

    # More targeted fallback:
    # Find the last occurrence of 'Ingredients' before 'Nutrition Facts'
    lower = text.lower()
    nutrition_idx = lower.find("nutrition facts")

    if nutrition_idx != -1:
        before_nutrition = text[:nutrition_idx]
        last_ing_idx = before_nutrition.lower().rfind("ingredients")
        if last_ing_idx != -1:
            candidate = clean_text(text[last_ing_idx:nutrition_idx])
            if any(word.lower() in candidate.lower() for word in ["water", "syrup", "juice", "flavors", "salt"]):
                segment = candidate

    return segment


def extract_nutrition_facts(full_text):
    """
    Capture nutrition facts section from 'Nutrition Facts' until recommendation/footer section.
    """
    return extract_between(
        clean_text(full_text),
        "Nutrition Facts",
        ["You're Going to Love These", "Sign up to get", "Help", "Company"]
    )


def scrape_one_olipop_product(product_url):
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    name = ""
    number_of_photos = ""
    price = ""
    discounted_price = ""
    ingredients = ""
    nutrition_facts = ""

    # 1. First scrape Shopify product JSON.
    # This gives stable product name, base price, and number of photos.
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

    # 2. Then scrape HTML for visible sale prices, ingredients, and nutrition facts.
    # If this fails, we still keep name / price / photos from JSON.
    try:
        html_response = requests.get(product_url, headers=headers, timeout=20)
        html_response.raise_for_status()

        soup = BeautifulSoup(html_response.text, "html.parser")
        full_text = soup.get_text(" ")

        visible_price, visible_discounted_price = extract_olipop_visible_prices(full_text)

        # Visible page prices override JSON because discounts are shown in HTML, not compare_at_price.
        if visible_price:
            price = visible_price

        if visible_discounted_price:
            discounted_price = visible_discounted_price

        ingredients = extract_ingredients(full_text)
        nutrition_facts = extract_nutrition_facts(full_text)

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

        try:
            detail = scrape_one_olipop_product(product_url)
        except Exception as e:
            print(f"Failed: {product_url}")
            print("Error type:", type(e).__name__)
            print("Error message:", repr(e))
            detail = {
                "name_from_product_page": "",
                "price_from_product_page": "",
                "discounted_price_from_product_page": "",
                "number of photos": "",
                "flavor": "",
                "ingredients": "",
                "nutrition facts": ""
            }

        product_details.append(detail)
        time.sleep(0.5)

    details_df = pd.DataFrame(product_details)

    # Fill list-page price fields from product page if list-page price is blank.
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

    # Product page name can be used to verify list-page product name.
    # Final CSV keeps the required "product name" column.
    df["number of photos"] = details_df["number of photos"]
    df["flavor"] = details_df["flavor"]
    df["ingredients"] = details_df["ingredients"]
    df["nutrition facts"] = details_df["nutrition facts"]

    df = df.fillna("")

    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")

    print("\nSaved to", OUTPUT_CSV)
    print(df)


if __name__ == "__main__":
    main()