import requests, json
from json_safe import safe_json_extract

OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "llama3"
TIMEOUT = 120

def call_ollama(system_prompt, user_prompt):
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "stream": False
    }

    r = requests.post(OLLAMA_URL, json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    data = safe_json_extract(r.text)
    return data["message"]["content"]
