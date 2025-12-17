# conversation.py

import json
from ollama_client import call_ollama
from memory import USER_MEMORY


def update_preferences(text):
    """Extract and accumulate filtering preferences from user's message."""
    prefs = USER_MEMORY["preferences"]
    t = text.lower()

    # Budget
    if "under" in t or "below" in t:
        import re
        m = re.search(r'\d+', t)
        if m:
            prefs["price_max"] = float(m.group())

    # Connectivity
    if "2.4" in t or "ghz" in t:
        prefs["connectivity"] = "2.4ghz"
    if "bluetooth" in t:
        prefs["connectivity"] = "bluetooth"
    if "usb" in t or "dongle" in t:
        prefs["connectivity"] = "usb"

    # Compatibility
    if "mac" in t or "macos" in t:
        prefs["compatibility"] = "mac"
    if "windows" in t:
        prefs["compatibility"] = "windows"

    # Brand
    brands = ["logitech", "hp", "razer", "apple", "asus", "lenovo"]
    for b in brands:
        if b in t:
            prefs["brand"] = b

    USER_MEMORY["preferences"] = prefs
    USER_MEMORY["last_query"] = text


def explain(user_input, products):
    update_preferences(user_input)

    category = USER_MEMORY["current_category"]
    prefs = USER_MEMORY["preferences"]
    last_q = USER_MEMORY["last_query"]

    system = f"""
You are a product recommendation assistant.

RULES (MUST FOLLOW):
1. NEVER switch category unless user explicitly requests it.
2. Current category: {category}
3. Apply ALL preferences cumulatively:
{json.dumps(prefs, indent=2)}
4. NEVER introduce unrelated item types.
5. Summaries MUST stay inside the same category.
6. Ask ONE relevant follow-up question about the same category.
7. Summaries = title, price, rating, relevance.
8. Maintain context using last_query: "{last_q}"

USER MESSAGE:
{user_input}

PRODUCT DATA:
{json.dumps(products, indent=2)}
"""

    return call_ollama(system, user_input)
