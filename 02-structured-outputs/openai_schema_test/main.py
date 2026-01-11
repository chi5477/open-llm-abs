import os
import json
import time
import requests
from jsonschema import validate, ValidationError
from tqdm import trange

# 使用 OpenAI-compatible endpoint。
# 你可以設成官方 https://api.openai.com/v1 或者其他相容端點。
OPENAI_BASE = os.getenv("OPENAI_BASE", "https://api.openai.com/v1")
OPENAI_KEY = os.getenv("OPENAI_API_KEY", "")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini-2024-07-18")

schema = {
    "name": "PeopleBatch",
    "schema": {
        "type": "object",
        "properties": {
            "request_id": {"type": "string", "pattern": "^REQ-[0-9]{4}$"},
            "items": {
                "type": "array",
                "minItems": 3,
                "maxItems": 3,
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "minLength": 2, "maxLength": 12},
                        "age": {"type": "integer", "minimum": 18, "maximum": 65},
                        "city": {"type": "string", "enum": ["Taipei", "Tokyo", "Seoul"]},
                        "role": {"type": "string", "enum": ["engineer", "designer", "pm"]},
                        "skills": {
                            "type": "array",
                            "minItems": 2,
                            "maxItems": 4,
                            "items": {"type": "string", "minLength": 2, "maxLength": 10},
                        },
                        "meta": {
                            "type": "object",
                            "properties": {
                                "active": {"type": "boolean"},
                                "score": {"type": "number", "minimum": 0, "maximum": 100},
                            },
                            "required": ["active", "score"],
                            "additionalProperties": False,
                        },
                    },
                    "required": ["name", "age", "city", "role", "skills", "meta"],
                    "additionalProperties": False,
                },
            },
            "notes": {"type": "string", "maxLength": 40},
        },
        "required": ["request_id", "items", "notes"],
        "additionalProperties": False,
    },
    "strict": True,
}

prompt = (
    "請產出 3 筆人員資料，每筆都有 name/age/city/role/skills/meta。"
    "請附上一段 notes，內容不超過 40 字。"
    "使用繁體中文內容；只回傳 JSON，符合 schema。"
)

def call_openai(n=5, timeout=60):
    headers = {
        "Authorization": f"Bearer {OPENAI_KEY}",
        "Content-Type": "application/json",
    }
    url = f"{OPENAI_BASE}/responses"
    payload = {
        "model": MODEL,
        "input": prompt,
        "response_format": {"type": "json_schema", "json_schema": schema},
    }
    ok, total_ms = 0, 0.0
    for _ in trange(n, desc="OpenAI json_schema"):
        start = time.perf_counter()
        res = requests.post(url, headers=headers, json=payload, timeout=timeout)
        elapsed = time.perf_counter() - start
        res.raise_for_status()
        data = res.json()
        text = data.get("output", {}).get("content", [{}])[0].get("text", "")
        try:
            obj = json.loads(text)
            validate(instance=obj, schema=schema["schema"])  # local validation
            ok += 1
            total_ms += elapsed * 1000.0
        except (json.JSONDecodeError, ValidationError):
            pass
    avg = (total_ms / ok) if ok else None
    print(f"OpenAI json_schema pass: {ok}/{n} | avg latency: {avg:.1f} ms" if avg else f"OpenAI json_schema pass: {ok}/{n} | avg latency: N/A")

if __name__ == "__main__":
    assert OPENAI_KEY, "請設 OPENAI_API_KEY 環境變數"
    call_openai(n=5)

