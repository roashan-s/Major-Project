import re

def sanitize_cypher(c):
    c = c.strip()

    start = re.search(r"(MATCH|WITH|RETURN|CALL)\b", c, flags=re.IGNORECASE)
    if start:
        c = c[start.start():]

    c = re.sub(r"MATCH\s+p\s*=.*?\)", "MATCH (p:Product)", c, flags=re.IGNORECASE)

    limit_m = re.search(r"LIMIT\s+\d+", c, flags=re.IGNORECASE)
    order_m = re.search(r"ORDER\s+BY\s+.*", c, flags=re.IGNORECASE)
    if limit_m and order_m and limit_m.start() < order_m.start():
        order_clause = order_m.group(0)
        c = re.sub(r"ORDER\s+BY\s+.*", "", c, flags=re.IGNORECASE)
        c = c.replace(limit_m.group(0), f"{order_clause}\n{limit_m.group(0)}")

    c = re.sub(r"replace\(\s*(p\.product_price)", r"replace(toString(\1)", c)

    c = re.sub(r"(\w+)\s*:\s*gt\((\d+)\)", r"p.\1 > \2", c, flags=re.IGNORECASE)
    c = re.sub(r"(\w+)\s*:\s*gte\((\d+)\)", r"p.\1 >= \2", c, flags=re.IGNORECASE)

    # AUTO-INJECT RETURN FIELDS
    c = re.sub(
        r"RETURN\s+.*",
        "RETURN p.product_title AS title, p.product_url AS url, "
        "p.product_price AS price_raw, p.price_num AS price, p.rating_num AS rating",
        c,
        flags=re.IGNORECASE
    )

    return c.strip()
