import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


LIST_URL = "https://www.coca-cola.com/us/en/brands/simply/products/pop#shop"
BASE_URL = "https://www.coca-cola.com"


def clean_text(text):
    if text is None:
        return ""
    return " ".join(str(text).split())


def get_parent_class_chain(tag, max_levels=10):
    chain = []
    parent = tag

    for _ in range(max_levels):
        if parent is None:
            break

        tag_name = parent.name
        class_list = parent.get("class") or []
        class_text = " ".join(class_list)
        tag_id = parent.get("id") or ""

        chain.append(f"{tag_name} id={tag_id} class={class_text}")
        parent = parent.parent

    return " | ".join(chain)


def inspect_links_and_text():
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(LIST_URL, headers=headers, timeout=30)
    print("Status code:", response.status_code)
    print("Final URL:", response.url)
    print("Content type:", response.headers.get("content-type"))
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    print("\n" + "=" * 100)
    print("PAGE TITLE")
    print(clean_text(soup.title.get_text()) if soup.title else "")

    print("\n" + "=" * 100)
    print("HEADINGS")
    for heading in soup.find_all(["h1", "h2", "h3", "h4"]):
        text = clean_text(heading.get_text())
        if text:
            print("-", text)

    print("\n" + "=" * 100)
    print("ALL LINKS CONTAINING product / pop / shop / simply")
    links = soup.find_all("a", href=True)

    count = 0
    for raw_order, link in enumerate(links, start=1):
        href = link.get("href", "")
        text = clean_text(link.get_text())
        full_url = urljoin(BASE_URL, href)

        combined = f"{href} {text}".lower()

        if any(k in combined for k in ["product", "pop", "shop", "simply"]):
            count += 1
            print("=" * 100)
            print("RAW ORDER:", raw_order)
            print("TEXT:", text)
            print("URL:", full_url)
            print("CLASS CHAIN:")
            print(get_parent_class_chain(link))

    print("\nMatched links:", count)

    print("\n" + "=" * 100)
    print("KEYWORD SNIPPETS FROM PAGE TEXT")

    full_text = clean_text(soup.get_text(" "))

    keywords = [
        "Simply Pop",
        "Raspberry",
        "Strawberry",
        "Pineapple",
        "Fruit Punch",
        "Citrus",
        "Nutrition Facts",
        "Ingredients",
        "Calories",
        "Total Fat",
        "Sodium",
        "Total Carbohydrate",
        "Dietary Fiber",
        "Total Sugars",
        "Protein",
    ]

    for keyword in keywords:
        idx = full_text.lower().find(keyword.lower())
        if idx != -1:
            start = max(0, idx - 300)
            end = min(len(full_text), idx + 1200)

            print("\n" + "-" * 100)
            print("KEYWORD:", keyword)
            print(full_text[start:end])

    print("\n" + "=" * 100)
    print("IMAGE CANDIDATES")

    img_count = 0
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src") or ""
        alt = clean_text(img.get("alt") or "")

        if not src:
            continue

        full_src = urljoin(BASE_URL, src)

        if any(k in (alt + " " + full_src).lower() for k in ["simply", "pop", "raspberry", "strawberry", "pineapple", "fruit", "citrus"]):
            img_count += 1
            print({
                "alt": alt,
                "src": full_src[:250]
            })

    print("\nMatched images:", img_count)


if __name__ == "__main__":
    inspect_links_and_text()