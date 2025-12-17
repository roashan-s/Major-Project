# cypher_generator.py

import json
from memory import USER_MEMORY
from ollama_client import call_ollama


def build_preference_filters():
    """Return Cypher WHERE clauses based on cumulative user preferences."""
    prefs = USER_MEMORY["preferences"]
    filters = []

    # price
    if "price_max" in prefs:
        filters.append(f"p.price_num <= {prefs['price_max']}")

    # connectivity
    if "connectivity" in prefs:
        filters.append(f"toLower(f.text) CONTAINS '{prefs['connectivity']}'")

    # compatibility
    if "compatibility" in prefs:
        filters.append(f"toLower(f.text) CONTAINS '{prefs['compatibility']}'")

    # brand
    if "brand" in prefs:
        filters.append(f"toLower(p.product_title) CONTAINS '{prefs['brand']}'")

    return filters


def build_safe_prompt(question):
    prefs = USER_MEMORY["preferences"]

    filters_text = json.dumps(prefs, indent=2)

    return f"""
You generate VALID Cypher queries ONLY. 
Follow these STRICT rules:

RULES (MUST OBEY):
- MATCH pattern must be exactly:
    MATCH (p:Product)-[:HAS_FEATURE]->(f:Feature)
- ALL filtering MUST go into WHERE (never inside MATCH).
- NEVER nest WHERE clauses.
- NEVER use CREATE, MERGE, DELETE.
- ORDER: RETURN → ORDER BY → LIMIT ONLY.

APPLY ALL USER PREFERENCES (combine them):
{filters_text}

USER QUESTION:
"{question}"

Generate ONE valid Cypher query + NOTHING ELSE.
"""


def generate_cypher(question):
    prompt = build_safe_prompt(question)
    system = "You output only Cypher. No explanation, no narrative."
    cypher = call_ollama(system, prompt).strip()

    # Auto-repair if needed
    if "WHERE WHERE" in cypher or "{product" in cypher:
        cypher = (
            "MATCH (p:Product)-[:HAS_FEATURE]->(f:Feature)\n"
            "WHERE " + " AND ".join(build_preference_filters()) + "\n"
            "RETURN p.product_title AS title, p.product_url AS url, "
            "p.product_price AS price_raw, p.price_num AS price, p.rating_num AS rating "
            "ORDER BY p.price_num LIMIT 20"
        )

    return cypher
