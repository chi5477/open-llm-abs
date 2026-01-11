import json
import requests
from jsonschema import validate, ValidationError
from tqdm import trange

OLLAMA_URL = "http://35.206.243.165:11434/api/chat"
MODEL = "qwen2.5:7b"

schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "age": {"type": "number"},
        "city": {"type": "string"},
    },
    "required": ["name", "age", "city"],
    "additionalProperties": False,
}

base_prompt = "請回傳一個人資料，內容要合理。"

def call_ollama(prompt, use_schema_in_prompt):
    if use_schema_in_prompt:
        prompt = (
            base_prompt
            + "\\n請嚴格依照以下 JSON schema 輸出：\\n"
            + json.dumps(schema, ensure_ascii=False)
        )
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "format": schema,
        "stream": False,
        "options": {"temperature": 0},
    }
    res = requests.post(OLLAMA_URL, json=payload, timeout=120)
    res.raise_for_status()
    return res.json()["message"]["content"]

def is_valid_json(text):
    try:
        data = json.loads(text)
        validate(instance=data, schema=schema)
        return True, data
    except (json.JSONDecodeError, ValidationError):
        return False, None

def run(label, use_schema_in_prompt, n=20):
    ok = 0
    for _ in trange(n, desc=label):
        content = call_ollama(base_prompt, use_schema_in_prompt)
        valid, _ = is_valid_json(content)
        ok += valid
    return ok, n

if __name__ == "__main__":
    a_ok, a_n = run("A", use_schema_in_prompt=False, n=20)
    b_ok, b_n = run("B", use_schema_in_prompt=True, n=20)
    print(f"A (no schema in prompt): {a_ok}/{a_n}")
    print(f"B (schema in prompt): {b_ok}/{b_n}")
