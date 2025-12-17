import requests
from neo4j import GraphDatabase

# ===================== CONFIG =====================
RAPIDAPI_KEY = "YOUR_RAPIDAPI_KEY_HERE"
RAPIDAPI_HOST = "real-time-amazon-data.p.rapidapi.com"

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASS = "Roashu17$"
# ==================================================

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASS))


# ======================================================
# HELPERS
# ======================================================
def clean_price(value):
    if not value:
        return None
    s = str(value).replace("$", "").replace(",", "").replace("₹", "")
    try:
        return float(s)
    except:
        return None

def clean_rating(value):
    try:
        return float(value)
    except:
        return None


# ======================================================
# 1️⃣ VALID ROOT CATEGORIES TO SCAN
# These categories WORK with /best-sellers
# ======================================================
ROOT_CATEGORIES = [
    "electronics",
    "computers",
    "office_products",
    "videogames",
    "home_kitchen",
    "arts_and_crafts"
]


# ======================================================
# 2️⃣ FETCH BEST SELLER ASINs FROM A ROOT CATEGORY
# ======================================================
def get_best_sellers(category):
    url = "https://real-time-amazon-data.p.rapidapi.com/best-sellers"
    headers = {
        "x-rapidapi-key": RAPIDAPI_KEY,
        "x-rapidapi-host": RAPIDAPI_HOST
    }
    params = {"category": category, "country": "US"}

    print(f"📌 Fetching best sellers in: {category}")
    r = requests.get(url, headers=headers, params=params)
    r.raise_for_status()

    items = r.json().get("data", {}).get("best_sellers", [])
    asins = [item.get("asin") for item in items if item.get("asin")]
    return asins


# ======================================================
# 3️⃣ VALID CATEGORY DISCOVERY
# From best-sellers results → extract valid categories
# ======================================================
def discover_valid_categories():
    found_categories = set()

    for root in ROOT_CATEGORIES:
        try:
            asins = get_best_sellers(root)
            if not asins:
                continue

            # Look at product details for CATEGORY field
            for asin in asins[:5]:  # sample few items
                details = get_product_details(asin)
                data = details.get("data", {})
                cat = data.get("category")
                sub = data.get("subcategory")

                if cat: found_categories.add(cat)
                if sub: found_categories.add(sub)

        except Exception as e:
            print(f"⚠ Error scanning {root}: {e}")

    print("\n📦 Valid discovered categories:", found_categories)
    return list(found_categories)


# ======================================================
# 4️⃣ PRODUCTS BY CATEGORY
# ======================================================
def get_products_by_category(cat):
    url = "https://real-time-amazon-data.p.rapidapi.com/products-by-category"

    headers = {
        "x-rapidapi-key": RAPIDAPI_KEY,
        "x-rapidapi-host": RAPIDAPI_HOST
    }

    params = {"category": cat, "country": "US"}

    print(f"📌 Fetching products for category: {cat}")
    r = requests.get(url, headers=headers, params=params)
    r.raise_for_status()

    items = r.json().get("data", {}).get("products", [])
    return [item.get("asin") for item in items if item.get("asin")]


# ======================================================
# 5️⃣ PRODUCT DETAILS & REVIEWS
# ======================================================
def get_product_details(asin):
    url = "https://real-time-amazon-data.p.rapidapi.com/product-details"

    headers = {
        "x-rapidapi-key": RAPIDAPI_KEY,
        "x-rapidapi-host": RAPIDAPI_HOST
    }

    params = {"asin": asin, "country": "US"}
    r = requests.get(url, headers=headers, params=params)
    r.raise_for_status()

    return r.json()


def get_product_reviews(asin):
    url = "https://real-time-amazon-data.p.rapidapi.com/product-reviews"

    headers = {
        "x-rapidapi-key": RAPIDAPI_KEY,
        "x-rapidapi-host": RAPIDAPI_HOST
    }

    params = {"asin": asin, "country": "US"}
    r = requests.get(url, headers=headers, params=params)
    r.raise_for_status()

    return r.json().get("data", {}).get("reviews", [])


# ======================================================
# 6️⃣ INSERT INTO NEO4J
# ======================================================
def upsert_product(tx, asin, product, reviews, category_name):
    data = product.get("data", {})

    title = data.get("title")
    price_raw = data.get("price")
    price_num = clean_price(price_raw)
    rating_num = clean_rating(data.get("rating"))
    url = data.get("url")
    photo = data.get("main_image")
    brand = data.get("brand")
    features = data.get("feature_bullets") or []

    # PRODUCT
    tx.run("""
        MERGE (p:Product {asin: $asin})
        SET p.product_title = $title,
            p.product_price = $price_raw,
            p.price_num = $price_num,
            p.rating_num = $rating_num,
            p.product_url = $url,
            p.product_photo = $photo
    """, asin=asin, title=title, price_raw=price_raw, price_num=price_num,
         rating_num=rating_num, url=url, photo=photo)

    # BRAND
    if brand:
        tx.run("""
            MERGE (b:Brand {name: $brand})
            WITH b
            MATCH (p:Product {asin: $asin})
            MERGE (p)-[:BRAND]->(b)
        """, asin=asin, brand=brand)

    # CATEGORY
    tx.run("""
        MERGE (c:Category {name: $cat})
        WITH c
        MATCH (p:Product {asin: $asin})
        MERGE (p)-[:IN_CATEGORY]->(c)
    """, asin=asin, cat=category_name)

    # FEATURES
    for feat in features:
        tx.run("""
            MERGE (f:Feature {text: $feat})
            WITH f
            MATCH (p:Product {asin: $asin})
            MERGE (p)-[:HAS_FEATURE]->(f)
        """, feat=feat, asin=asin)

    # REVIEWS
    for r in reviews:
        review_id = (
            r.get("id") or 
            f"{asin}-{r.get('reviewer_name','unknown')}-{r.get('date','nodate')}"
        )

        tx.run("""
            MERGE (rev:Review {id: $review_id})
            SET rev.reviewer_name = $reviewer_name,
                rev.rating = $rating,
                rev.title = $review_title,
                rev.body = $body,
                rev.date = $date,
                rev.verified = $verified
            WITH rev
            MATCH (p:Product {asin: $asin})
            MERGE (p)-[:HAS_REVIEW]->(rev)
        """,
        review_id=review_id,
        reviewer_name=r.get("reviewer_name"),
        rating=clean_rating(r.get("rating")),
        review_title=r.get("review_title"),
        body=r.get("review_text"),
        date=r.get("date"),
        verified=r.get("verified_purchase"),
        asin=asin)


# ======================================================
# 7️⃣ MASTER PIPELINE
# ======================================================
def run_pipeline():
    print("🔍 Discovering valid categories using /best-sellers...")
    categories = discover_valid_categories()

    all_asins = set()

    # Get ASINs for each discovered valid category
    for cat in categories:
        try:
            asins = get_products_by_category(cat)
            all_asins.update((asin, cat) for asin in asins)
        except Exception as e:
            print(f"⚠ Error fetching category {cat}: {e}")

    # Insert products into Neo4j
    with driver.session() as session:
        for asin, cat in all_asins:
            try:
                product_data = get_product_details(asin)
                reviews = get_product_reviews(asin)
                session.execute_write(upsert_product, asin, product_data, reviews, cat)
                print(f"✔ Inserted {asin}")
            except Exception as e:
                print(f"⚠ Error processing ASIN {asin}: {e}")

    print("\n✅ Amazon KG Sync Complete!")


# ======================================================
if __name__ == "__main__":
    run_pipeline()
    driver.close()
