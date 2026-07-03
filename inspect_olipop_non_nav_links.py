import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


LIST_URL = "https://drinkolipop.com/?srsltid=AfmBOopuvIIZsTR44Pp8FsU2dEIrn3jBeRAJ4nSR-RUDZ1r_9eGjjPFn"
BASE_URL = "https://drinkolipop.com"


EXCLUDE_KEYWORDS = [
    "site-nav",
    "dropdown",
    "header",
    "footer",
    "menu",
    "drawer",
    "mobile-nav",
]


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


def is_excluded(class_chain):
    lower_chain = class_chain.lower()
    return any(keyword in lower_chain for keyword in EXCLUDE_KEYWORDS)


def inspect_non_nav_product_links():
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(LIST_URL, headers=headers, timeout=20)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    links = soup.find_all("a", href=True)

    results = []

    for raw_order, link in enumerate(links, start=1):
        href = link.get("href", "")
        text = clean_text(link.get_text())

        if "/products/" not in href:
            continue

        class_chain = get_parent_class_chain(link)

        if is_excluded(class_chain):
            continue

        results.append({
            "raw_order": raw_order,
            "text": text,
            "url": urljoin(BASE_URL, href),
            "class_chain": class_chain
        })

    print(f"Found {len(results)} non-nav product links.\n")

    for item in results:
        print("=" * 100)
        print("RAW ORDER:", item["raw_order"])
        print("TEXT:", item["text"])
        print("URL:", item["url"])
        print("CLASS CHAIN:", item["class_chain"])


if __name__ == "__main__":
    inspect_non_nav_product_links()