import requests
import json

RAPIDAPI_KEY = "a762f9fa02msh6935d6f5fb7401fp199c64jsnd5fda22163c0"
HOST = "real-time-amazon-data.p.rapidapi.com"

ASINS = [
    "B07ZPKN6YR",   # Logitech mouse
    "B0B3MQZ4RP",   # HP wired keyboard
    "B09LHC2KMQ",   # Logitech mouse pad
]

OUTPUT = "products.json"


def get_details(asin):
    url = f"https://{HOST}/product-details"
    headers = {
        "x-rapidapi-key": RAPIDAPI_KEY,
        "x-rapidapi-host": HOST
    }
    params = {"asin": asin, "country": "US"}

    try:
        r = requests.get(url, headers=headers, params=params)
        r.raise_for_status()
        return r.json().get("data", {})
    except Exception as e:
        print(f"⚠ Error fetching {asin}: {e}")
        return None


def main():
    products = []

    for asin in ASINS:
        print(f"📌 Fetching: {asin}")
        data = get_details(asin)

        if not data:
            continue

        product = {
            "asin": asin,
            "title": data.get("title"),
            "price": data.get("price"),
            "rating": data.get("rating"),
            "url": data.get("url"),
            "image": data.get("main_image"),
            "brand": data.get("brand"),
            "features": data.get("feature_bullets") or []
        }

        products.append(product)

    # save JSON
    if products:
        with open(OUTPUT, "w", encoding="utf-8") as f:
            json.dump(products, f, indent=4)
        print(f"✅ JSON saved: {OUTPUT}")
    else:
        print("❌ No products found")


if __name__ == "__main__":
    main()
