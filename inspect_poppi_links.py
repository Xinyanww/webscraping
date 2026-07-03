import requests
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


def inspect_poppi_links():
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
        class_chain = get_parent_class_chain(link)

        product_links.append({
            "raw_order": raw_order,
            "text": text,
            "url": full_url,
            "class_chain": class_chain
        })

    print(f"Found {len(product_links)} product links.\n")

    for item in product_links:
        print("=" * 120)
        print("RAW ORDER:", item["raw_order"])
        print("TEXT:", item["text"])
        print("URL:", item["url"])
        print("CLASS CHAIN:")
        print(item["class_chain"])


if __name__ == "__main__":
    inspect_poppi_links()