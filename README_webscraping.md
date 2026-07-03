# Web Scraping

## Overview

This task collects marketing-relevant product information from both list pages and product pages across three beverage websites:

1. **OLIPOP**
   - List page: `https://drinkolipop.com/?srsltid=AfmBOopuvIIZsTR44Pp8FsU2dEIrn3jBeRAJ4nSR-RUDZ1r_9eGjjPFn`
   - Example product page: `https://drinkolipop.com/products/banana-cream`

2. **Poppi**
   - List page: `https://drinkpoppi.com/collections/drinks`
   - Example product page: `https://drinkpoppi.com/products/shirley-temple`

3. **Coca-Cola Simply Pop**
   - List page: `https://www.coca-cola.com/us/en/brands/simply/products/pop#shop`
   - Product page: `https://www.coca-cola.com/us/en/brands/simply/products/pop`

The final output is saved as:

```text
 task1_final.csv
```

## Executive Summary

The three websites required different scraping strategies. For OLIPOP and Poppi, inspection showed that product pages exposed Shopify-style JSON endpoints at `/products/<handle>.js`. These endpoints returned structured fields such as `title`, `price`, `compare_at_price`, `variants`, and `images`, so I combined DOM-based list-page parsing with Shopify JSON product endpoints. Coca-Cola Simply Pop followed a different structure. The list URL ends with `#shop`, which is an in-page anchor rather than a separate collection page, and the five Simply Pop products are embedded as sections within the same static HTML document. Since the required product names, nutrition facts, ingredients, and image references were available in the static HTML, I parsed the page directly with `requests` and `BeautifulSoup` rather than using browser automation.

A key challenge was distinguishing true product cards from repeated links in headers, dropdown menus, and promotional sections. To address this, I inspected the parent element hierarchy of product links and used the surrounding DOM structure to identify the main product-listing regions.

## Output Format

The final CSV follows the required format:

```text
URL, list/product page, product name, price, discounted price, position, number of photos, flavor, ingredients, nutrition facts
```

Each row corresponds to one product that appeared on one of the specified list pages. The final output combines list-page information and product-page information where available.

### Field Interpretation

- `URL`: the product page URL when a distinct product page exists; for Coca-Cola, the shared Simply Pop product page is used because all five products are embedded on the same page.
- `list/product page`: marked as `list+product` to indicate that each final row combines list-page and product-page information.
- `product name`: product name collected from the list page and checked against the product page where possible.
- `price`: regular price available on the list page or product page.
- `discounted price`: sale or discounted price when explicitly available on the specified pages.
- `position`: product order on the list page, based on the order of product cards in the HTML/DOM.
- `number of photos`: number of product photos extracted from product JSON or product page HTML.
- `flavor`: flavor name inferred from the product name or product section.
- `ingredients`: ingredient list extracted from the product page.
- `nutrition facts`: nutrition facts extracted from the product page.

## Methodological Approach

The scraping workflow followed four main stages:

1. **Inspect list page links**
   - Extract all links from the list page.
   - Filter for candidate product links, such as URLs containing `/products/`.
   - Print link text, raw order, URL, and parent element hierarchy for diagnosis.

2. **Identify the true product-listing region**
   - Exclude links from header menus, navigation dropdowns, promotional banners, footers, and repeated non-product sections.
   - Inspect the parent element hierarchy, i.e., the chain of ancestor HTML elements and their class names, to determine whether each link belongs to the main product-listing region.
   - Use DOM structure rather than product URLs alone, because the same product links can appear repeatedly in navigation menus and dropdowns.

3. **Scrape list-page fields**
   - Collect the first 10 products on each list page, or fewer when fewer than 10 products are available.
   - Store product name, position, price, discounted price, and product URL where available.

4. **Scrape product-page fields**
   - Visit the product pages for all products collected from the list pages.
   - Extract product name, number of photos, flavor, ingredients, and nutrition facts.
   - Use Shopify JSON endpoints when available and static HTML parsing where the required information is embedded directly in the page.

## Site-Specific Scraping Logic

### 1. OLIPOP

The OLIPOP list page contained many repeated product links, including links in navigation dropdowns and header sections. Therefore, simply taking the first 10 `/products/` links would have produced incorrect results.

The list-page scraper first inspected all product links and printed their parent element hierarchy. The true main product section was identified by the following DOM structure:

```text
main-content
  -> shopify-section section-flavours-slider
      -> product-card
```

This section was treated as the main product-listing region because:

1. It appeared inside the page's main content area rather than the header, navigation menu, or footer.
2. The class name `section-flavours-slider` indicated that the section displayed beverage flavors.
3. Each item inside the section was represented as a `product-card`.

After identifying this section, the first 10 main product cards were extracted in DOM order.

For product-page information, OLIPOP exposed Shopify-style product JSON endpoints such as:

```text
https://drinkolipop.com/products/blackberry-vanilla.js
```

The JSON endpoint was used for structured fields such as product title, base price, variants, and images. Ingredients and nutrition facts were extracted from the product page HTML.

The visible OLIPOP discounted price was not stored in the Shopify `compare_at_price` field. It appeared in the product page HTML as visible text, such as:

```text
One-time price $26.99 Old price $35.99
```

The final scraper combines Shopify JSON with HTML text extraction for the sale price.

### 2. Poppi

The Poppi list page also contained repeated product links in navigation and header elements. Inspection showed that the main collection products were located in the page's collection section rather than in the header navigation.

The scraper therefore filtered product links by checking whether their parent element hierarchy belonged to the main collection section. Product links in navigation groups, dropdown menus, and header sections were excluded.

Poppi product pages also exposed Shopify-style JSON endpoints such as:

```text
https://drinkpoppi.com/products/shirley-temple.js
```

These endpoints provided structured fields including title, price, variants, and image URLs. Product-page HTML was then used to extract ingredients and nutrition facts.

The Poppi pages provided regular prices but did not provide a clear product-level discounted price through either `compare_at_price` or visible sale-price text, so `discounted price` is left blank for Poppi products.

### 3. Coca-Cola Simply Pop

Coca-Cola Simply Pop required a different approach. The specified list URL was:

```text
https://www.coca-cola.com/us/en/brands/simply/products/pop#shop
```

The `#shop` suffix is an in-page anchor, meaning it points to a location within the same HTML document rather than to a separate collection page. Inspection of the static HTML showed that the product names, nutrition facts, ingredients, and image references were already present in the page source.

The page listed five Simply Pop flavor sections:

1. Simply® Pop Raspberry Prebiotic Soda
2. Simply® Pop Strawberry Prebiotic Soda
3. Simply® Pop Pineapple Mango Prebiotic Soda
4. Simply® Pop Fruit Punch Prebiotic Soda
5. Simply® Pop Citrus Punch Prebiotic Soda

Each flavor was represented by a product section with an identifiable container ID, such as:

```text
simply-pop-raspberry
simply-pop-strawberry
simply-pop-pineapple-mango
simply-pop-fruit-punch
simply-pop-citrus-punch
```

Since all required product details were available in static HTML, `requests` and `BeautifulSoup` were sufficient. Browser automation such as Playwright was not necessary.

Coca-Cola did not display product prices or discounted prices on the specified page, so those fields are left blank for Coca-Cola products.

## Validation and Debugging

After generating the initial CSV outputs, I manually checked the scraped fields against the source webpages and revised the extraction logic where needed.

For **OLIPOP**, the initial scraper left `discounted price` blank because it relied on the Shopify JSON field `compare_at_price`, which was empty. Manual inspection of snippets around dollar signs in the product-page HTML showed that the visible sale price appeared as:

```text
One-time price $26.99 Old price $35.99
```

The regular expression was revised to target this visible HTML text pattern.

For **Coca-Cola**, the initial ingredient extraction captured an earlier lowercase occurrence of `ingredients` in descriptive text instead of the actual ingredient list. The extraction rule was revised to target the uppercase `INGREDIENTS` marker used in the nutrition section, such as:

```text
INGREDIENTS CARBONATED WATER, ...
```

These validation checks helped distinguish genuinely unavailable fields from scraper errors. For example, Coca-Cola prices were left blank because no product price was available on the specified page, while Poppi discounted prices were left blank because no clear product-level discount field or visible sale price was found.

## Handling Missing Values

Some blank fields in the final CSV reflect information that was not available on the specified pages:

- **Coca-Cola Simply Pop** does not display product prices or discounted prices on the specified list/product page.
- **Poppi** provides regular prices but does not provide a clear product-level discounted price.
- **OLIPOP** displays a visible discounted price on the product page, so discounted prices are extracted from the product-page HTML.

No external retailer websites were used to fill missing prices, because the task asks for information available on the specified list and product pages.

## Output Summary

The final output contains 25 products:

```text
OLIPOP: 10 products
Poppi: 10 products
Coca-Cola Simply Pop: 5 products
```

Coca-Cola has fewer than 10 rows because the specified Simply Pop page lists only five available flavors.

## Repository Structure

Recommended repository structure:

```text
task1_webscraping/
├── README.md
├── task1_final.csv
├── scrape_olipop_list.py
├── scrape_olipop_full.py
├── scrape_poppi_list.py
├── scrape_poppi_full.py
├── scrape_coke_full.py
├── merge_task1_csv.py
└── inspection/
    └── inspection and debugging scripts
```

Inspection scripts are included to document how page structures were diagnosed before writing the final scrapers.

## How to Run

Install dependencies:

```bash
pip install requests beautifulsoup4 pandas
```

Run the site-level scrapers:

```bash
python scrape_olipop_list.py
python scrape_olipop_full.py

python scrape_poppi_list.py
python scrape_poppi_full.py

python scrape_coke_full.py
```

Merge all outputs:

```bash
python merge_task1_csv.py
```

The merged file will be saved as:

```text
task1_final.csv
```

## Implementation Notes

The scraping code uses `requests` and `BeautifulSoup` for HTML parsing, and `pandas` for CSV processing.

For Shopify-style websites, product JSON endpoints were used when available because they provide a structured and stable source for product title, price, variants, and image URLs.

For horizontally scrolling product sections, product position is defined by the order of product cards in the HTML/DOM, not by manual scrolling order in the browser.

For Coca-Cola Simply Pop, each flavor section was treated as a product because the page lists five distinct flavor sections with separate product names, nutrition facts, ingredients, and images.


## Technical Notes

- `requests` was used to retrieve the raw HTML content of each webpage.
- `BeautifulSoup` was used to parse the HTML and locate relevant tags, links, class names, parent containers, and visible text.
- DOM-based parsing refers to identifying product information based on the structure of the HTML document, including tags, class names, and parent-child element relationships.
- A Shopify JSON endpoint refers to a structured product data endpoint such as `/products/<handle>.js`, which can return fields such as product title, price, variants, and images.
- Browser automation tools such as Playwright are useful when key webpage content is rendered dynamically by JavaScript and is not available in the static HTML. In this task, Playwright was not needed because the required information could be retrieved from static HTML or Shopify JSON endpoints.