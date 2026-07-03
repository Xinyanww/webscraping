import json
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin


PRODUCT_URL = "https://drinkolipop.com/products/blackberry-vanilla"
BASE_URL = "https://drinkolipop.com"


def clean_text(text):
    if text is None:
        return ""
    return " ".join(text.split())


def get_shopify_product_js_url(product_url):
    """
    Shopify product pages often expose structured product data at:
    /products/product-handle.js

    Example:
    https://drinkolipop.com/products/blackberry-vanilla
    ->
    https://drinkolipop.com/products/blackberry-vanilla.js
    """
    parsed = urlparse(product_url)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}.js"


def inspect_shopify_product_json(product_url):
    js_url = get_shopify_product_js_url(product_url)

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    print("=" * 100)
    print("Trying Shopify product JSON:")
    print(js_url)

    response = requests.get(js_url, headers=headers, timeout=20)

    if response.status_code != 200:
        print("Could not fetch product .js JSON.")
        print("Status code:", response.status_code)
        return None

    product = response.json()

    print("\nProduct JSON keys:")
    print(product.keys())

    print("\nTitle:")
    print(product.get("title"))

    images = product.get("images", [])
    print("\nNumber of images from product JSON:")
    print(len(images))

    print("\nFirst few image URLs:")
    for img in images[:5]:
        print(img)

    print("\nVariants:")
    for variant in product.get("variants", []):
        print({
            "id": variant.get("id"),
            "title": variant.get("title"),
            "price": variant.get("price"),
            "compare_at_price": variant.get("compare_at_price"),
            "available": variant.get("available"),
        })

    return product


def inspect_product_page_html(product_url):
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    print("\n" + "=" * 100)
    print("Inspecting product page HTML:")
    print(product_url)

    response = requests.get(product_url, headers=headers, timeout=20)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    print("\nPage title:")
    print(clean_text(soup.title.get_text()) if soup.title else "")

    print("\nH1 / H2 / H3 headings:")
    for heading in soup.find_all(["h1", "h2", "h3"]):
        text = clean_text(heading.get_text())
        if text:
            print("-", text)

    full_text = clean_text(soup.get_text(" "))

    keywords = [
        "Flavor",
        "Ingredients",
        "Nutrition",
        "Nutrition Facts",
        "Calories",
        "Total Fat",
        "Total Carbohydrate",
        "Dietary Fiber",
        "Total Sugars",
        "Protein",
        "Sodium",
    ]

    print("\nKeyword snippets:")
    for keyword in keywords:
        idx = full_text.lower().find(keyword.lower())
        if idx != -1:
            start = max(0, idx - 200)
            end = min(len(full_text), idx + 800)
            print("\n" + "-" * 80)
            print(f"Keyword: {keyword}")
            print(full_text[start:end])

    print("\nImage candidates in HTML:")
    image_urls = []
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src") or ""
        alt = img.get("alt") or ""

        if not src:
            continue

        full_src = urljoin(BASE_URL, src)
        image_urls.append(full_src)

        print({
            "alt": clean_text(alt),
            "src": full_src[:180]
        })

    print("\nTotal img tags found in HTML:")
    print(len(image_urls))


if __name__ == "__main__":
    product_data = inspect_shopify_product_json(PRODUCT_URL)
    inspect_product_page_html(PRODUCT_URL)