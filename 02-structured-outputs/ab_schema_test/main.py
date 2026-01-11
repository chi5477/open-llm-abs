import json
import os
from pathlib import Path
import time
import requests
import argparse
from jsonschema import validate, ValidationError
from tqdm import trange

def resolve_base_url() -> tuple[str, str]:
    raw = os.getenv("OLLAMA_BASE_URL")
    if not raw:
        print(
            "環境變數 OLLAMA_BASE_URL 未設定，請先設定後再執行\n"
            "範例：\n"
            "  export OLLAMA_BASE_URL=http://<VM_PUBLIC_IP>:11434\n"
            "或（HTTPS 範例）：\n"
            "  export OLLAMA_BASE_URL=https://<your-domain>:11434\n",
            flush=True,
        )
        raise SystemExit(2)
    base = raw.rstrip("/")
    api = base if base.endswith("/api/chat") else f"{base}/api/chat"
    return base, api
MODEL = "qwen2.5:7b"

schema = {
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
}

base_prompt = (
    "請產出 3 筆人員資料，每筆都有 name/age/city/role/skills/meta。"
    "請附上一段 notes，內容不超過 40 字。"
    "注意：我可能會拿去做資料驗證，所以格式要很準。"
)

def call_ollama(prompt, use_schema_in_prompt, *, retries: int = 3, timeout: int = 120, api_url: str | None = None):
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
        "options": {"temperature": 0.7},
    }
    attempt = 0
    last_err = None
    while attempt < retries:
        attempt += 1
        start = time.perf_counter()
        try:
            url = api_url
            res = requests.post(url, json=payload, timeout=timeout)
            elapsed = time.perf_counter() - start
            res.raise_for_status()
            return res.json()["message"]["content"], elapsed
        except (requests.Timeout, requests.ConnectionError, requests.HTTPError) as e:
            last_err = e
            # 簡單退避：1s, 2s, 3s
            time.sleep(attempt)
    raise last_err

def is_valid_json(text):
    try:
        data = json.loads(text)
        validate(instance=data, schema=schema)
        return True, data
    except (json.JSONDecodeError, ValidationError):
        return False, None

LOG_DIR = Path(__file__).parent / "log"
LOG_DIR.mkdir(parents=True, exist_ok=True)


def _write_log(label: str, idx: int, payload: dict):
    fname = LOG_DIR / f"{label.lower()}_{idx:03d}.json"
    try:
        with fname.open("w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def run(label, use_schema_in_prompt, n=20, api_url: str | None = None):
    ok = 0
    total_ms = 0.0
    for i in trange(n, desc=label):
        try:
            content, elapsed = call_ollama(base_prompt, use_schema_in_prompt, api_url=api_url)
            valid, _ = is_valid_json(content)
            _write_log(label, i, {
                "label": label,
                "index": i,
                "use_schema_in_prompt": use_schema_in_prompt,
                "elapsed_ms": round(elapsed * 1000.0, 1),
                "valid": bool(valid),
                "raw": content,
            })
            if valid:
                ok += 1
                total_ms += elapsed * 1000.0
        except Exception as e:
            # 計作失敗
            _write_log(label, i, {
                "label": label,
                "index": i,
                "use_schema_in_prompt": use_schema_in_prompt,
                "error": str(e),
            })
    avg_ms = (total_ms / ok) if ok else None
    return ok, n, avg_ms

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AB test for Ollama structured outputs")
    sub = parser.add_subparsers(dest="cmd")
    ipsp = sub.add_parser("ip", help="set VM public IP or host")
    ipsp.add_argument("host", help="VM public IP or hostname (e.g., 1.2.3.4)")
    ipsp.add_argument("-n", type=int, help="runs per group")
    parser.add_argument("-n", type=int, default=3, help="runs per group")
    args = parser.parse_args()

    env_host = os.getenv("OLLAMA_HOST")
    host = args.host if args.cmd == "ip" else env_host
    api_url = make_ollama_url(host)

    a_ok, a_n, a_avg = run("A", use_schema_in_prompt=False, n=args.n, api_url=api_url)
    b_ok, b_n, b_avg = run("B", use_schema_in_prompt=True, n=args.n, api_url=api_url)
    a_line = f"A (no schema in prompt): {a_ok}/{a_n}"
    b_line = f"B (schema in prompt): {b_ok}/{b_n}"
    a_line += f" | avg latency: {a_avg:.1f} ms" if a_avg is not None else " | avg latency: N/A"
    b_line += f" | avg latency: {b_avg:.1f} ms" if b_avg is not None else " | avg latency: N/A"
    print(a_line)
    print(b_line)
