import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


LIST_URL = "https://drinkolipop.com/?srsltid=AfmBOopuvIIZsTR44Pp8FsU2dEIrn3jBeRAJ4nSR-RUDZ1r_9eGjjPFn"
BASE_URL = "https://drinkolipop.com"


def clean_text(text):
    """
    Clean extra spaces, line breaks, and tabs from text.
    """
    if text is None:
        return ""
    return " ".join(text.split())


def inspect_product_links():
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(LIST_URL, headers=headers, timeout=20)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    links = soup.find_all("a", href=True)

    product_links = []

    for raw_order, link in enumerate(links, start=1):
        href = link.get("href", "")
        text = clean_text(link.get_text())

        if "/products/" not in href:
            continue

        full_url = urljoin(BASE_URL, href)

        product_links.append({
            "raw_order": raw_order,
            "text": text,
            "url": full_url
        })

    print(f"Found {len(product_links)} product links.\n")

    for item in product_links:
        print(
            item["raw_order"],
            "|",
            item["text"],
            "|",
            item["url"]
        )


if __name__ == "__main__":
    inspect_product_links()