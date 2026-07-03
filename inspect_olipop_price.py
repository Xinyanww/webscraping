import re
import requests
from bs4 import BeautifulSoup


PRODUCT_URL = "https://drinkolipop.com/products/blackberry-vanilla"


def clean_text(text):
    if text is None:
        return ""
    return " ".join(str(text).split())


headers = {
    "User-Agent": "Mozilla/5.0"
}

response = requests.get(PRODUCT_URL, headers=headers, timeout=20)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")
full_text = clean_text(soup.get_text(" "))

# Print snippets around dollar signs.
for match in re.finditer(r"\$\s?\d+(?:\.\d{2})?", full_text):
    start = max(0, match.start() - 150)
    end = min(len(full_text), match.end() + 150)
    print("-" * 100)
    print(full_text[start:end])

# Try extracting OLIPOP visible sale price.
pattern = re.search(
    r"One Time\s+25%\s+Off\s+(\$\s?\d+(?:\.\d{2})?)\s+(\$\s?\d+(?:\.\d{2})?)",
    full_text,
    flags=re.IGNORECASE
)

print("\nExtracted one-time sale price:")
if pattern:
    discounted_price = pattern.group(1).replace(" ", "")
    regular_price = pattern.group(2).replace(" ", "")
    print("regular price:", regular_price)
    print("discounted price:", discounted_price)
else:
    print("No match.")