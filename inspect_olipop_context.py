import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


LIST_URL = "https://drinkolipop.com/?srsltid=AfmBOopuvIIZsTR44Pp8FsU2dEIrn3jBeRAJ4nSR-RUDZ1r_9eGjjPFn"
BASE_URL = "https://drinkolipop.com"


def clean_text(text):
    if text is None:
        return ""
    return " ".join(text.split())


def short_text(text, max_len=300):
    text = clean_text(text)
    if len(text) > max_len:
        return text[:max_len] + "..."
    return text


headers = {
    "User-Agent": "Mozilla/5.0"
}

response = requests.get(LIST_URL, headers=headers, timeout=20)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

links = soup.find_all("a", href=True)

target_orders = list(range(42, 52))

for raw_order, link in enumerate(links, start=1):
    href = link.get("href", "")
    text = clean_text(link.get_text())

    if raw_order not in target_orders:
        continue

    print("=" * 100)
    print("RAW ORDER:", raw_order)
    print("TEXT:", text)
    print("URL:", urljoin(BASE_URL, href))

    print("\nLink classes:")
    print(link.get("class"))

    parent = link.parent
    for level in range(1, 6):
        if parent is None:
            break

        print(f"\nPARENT LEVEL {level}")
        print("tag:", parent.name)
        print("id:", parent.get("id"))
        print("class:", parent.get("class"))
        print("text:", short_text(parent.get_text(), 500))

        parent = parent.parent