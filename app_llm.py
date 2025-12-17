# app_llm.py

import json
from neo4j import GraphDatabase

from memory import USER_MEMORY
from conversation import explain
from cypher_generator import generate_cypher
from cypher_sanitizer import sanitize_cypher


# === Neo4j connection ===
driver = GraphDatabase.driver(
    "bolt://localhost:7687",
    auth=("neo4j", "Roashu17$")
)


# === Intent detection ===
def is_search_query(text):
    keywords = [
        "mouse", "keyboard", "headset", "monitor",
        "under", "below", "best", "recommend",
        "gaming", "wireless", "2.4", "bluetooth",
        "mac", "compatible", "price"
    ]
    t = text.lower()
    return any(k in t for k in keywords)


# === Category detection ===
def detect_category(text):
    t = text.lower()

    if "mouse" in t:
        return "wireless mouse"
    if "keyboard" in t:
        return "keyboard"
    if "headset" in t:
        return "headset"

    return USER_MEMORY["current_category"]


# === Run Cypher ===
def run_cypher(query):
    query = sanitize_cypher(query)
    print("\n[FINAL CYPHER]\n" + query)

    with driver.session() as session:
        return [r.data() for r in session.run(query)]


# === Main loop ===
def main():
    print("\nLLM + Neo4j Recommender (FINAL VERSION)\n")

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() == "exit":
            break

        USER_MEMORY["last_query"] = user_input

        if is_search_query(user_input):
            category = detect_category(user_input)
            USER_MEMORY["current_category"] = category
            print(f"[CATEGORY LOCKED] → {category}")

            cypher = generate_cypher(user_input)
            print("\n[RAW CYPHER]\n", cypher)

            try:
                rows = run_cypher(cypher)
                print(f"\n[ROWS RETURNED]: {len(rows)}\n")

                print(explain(user_input, rows))

            except Exception as e:
                print("ERROR:", e)

        else:
            print(explain(user_input, []))


if __name__ == "__main__":
    main()
