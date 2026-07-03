import requests
from urllib.parse import urlparse


PRODUCT_URL = "https://drinkolipop.com/products/cherry-cola"


def get_shopify_product_js_url(product_url):
    parsed = urlparse(product_url)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}.js"


headers = {
    "User-Agent": "Mozilla/5.0"
}

urls_to_try = [
    PRODUCT_URL,
    get_shopify_product_js_url(PRODUCT_URL),
    "https://drinkolipop.com/products/cherry-cola-6g-fiber",
    "https://drinkolipop.com/products/cherry-cola-6g-fiber.js",
]

for url in urls_to_try:
    print("=" * 100)
    print("URL:", url)

    try:
        response = requests.get(url, headers=headers, timeout=20, allow_redirects=True)
        print("Status code:", response.status_code)
        print("Final URL:", response.url)
        print("Content type:", response.headers.get("content-type"))

        text = response.text[:500]
        print("First 500 chars:")
        print(text)

        if url.endswith(".js") and response.status_code == 200:
            try:
                data = response.json()
                print("JSON title:", data.get("title"))
                print("JSON price:", data.get("price"))
                print("JSON images:", len(data.get("images", [])))
            except Exception as e:
                print("JSON parse failed:", e)

    except Exception as e:
        print("Request failed:")
        print(e)