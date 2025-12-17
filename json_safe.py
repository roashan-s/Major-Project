import json

def safe_json_extract(text):
    decoder = json.JSONDecoder()
    idx = 0
    objs = []
    s = text.strip()

    while idx < len(s):
        try:
            obj, end = decoder.raw_decode(s, idx)
            objs.append(obj)
            idx = end
        except json.JSONDecodeError:
            break

    if not objs:
        raise ValueError("Could not parse Ollama JSON:\n" + text)

    return objs[-1]
