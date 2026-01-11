import json
import os
from pathlib import Path
from datetime import datetime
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


def _open_session_logs(label: str, base_url: str, api_url: str, n: int, timeout: int, retries: int):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    txt = LOG_DIR / f"{label.lower()}_{ts}.txt"
    jsl = LOG_DIR / f"{label.lower()}_{ts}.jsonl"
    try:
        with txt.open("a", encoding="utf-8") as f:
            f.write(f"session_start={ts}\n")
            f.write(f"base_url={base_url}\napi_url={api_url}\nmodel={MODEL}\n")
            f.write(f"n={n} timeout={timeout}s retries={retries}\n\n")
    except Exception:
        pass
    return txt, jsl


def _append_txt(txt_path: Path, line: str):
    try:
        with txt_path.open("a", encoding="utf-8") as f:
            f.write(line.rstrip("\n") + "\n")
    except Exception:
        pass


def _append_jsonl(jsonl_path: Path, obj: dict):
    try:
        with jsonl_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    except Exception:
        pass


def run(label, use_schema_in_prompt, n=20, api_url: str | None = None):
    ok = 0
    total_ms = 0.0
    base_url = (api_url or "").split("/api/chat")[0]
    txt_path, jsonl_path = _open_session_logs(
        label=label,
        base_url=base_url,
        api_url=api_url or "",
        n=n,
        timeout=120,
        retries=3,
    )
    for i in trange(n, desc=label):
        try:
            content, elapsed = call_ollama(base_prompt, use_schema_in_prompt, api_url=api_url)
            valid, _ = is_valid_json(content)
            _append_txt(txt_path, f"[{i}] elapsed_ms={elapsed*1000:.1f} valid={bool(valid)}")
            _append_jsonl(jsonl_path, {
                "label": label,
                "index": i,
                "use_schema_in_prompt": use_schema_in_prompt,
                "elapsed_ms": round(elapsed * 1000.0, 1),
                "valid": bool(valid),
                "raw": content,
                "base_url": base_url,
                "api_url": api_url,
            })
            if valid:
                ok += 1
                total_ms += elapsed * 1000.0
        except Exception as e:
            # 計作失敗
            _append_txt(txt_path, f"[{i}] error={str(e)}")
            _append_jsonl(jsonl_path, {
                "label": label,
                "index": i,
                "use_schema_in_prompt": use_schema_in_prompt,
                "error": str(e),
                "base_url": base_url,
                "api_url": api_url,
            })
    avg_ms = (total_ms / ok) if ok else None
    return ok, n, avg_ms

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AB test (env-only) for Ollama structured outputs")
    parser.add_argument("-n", type=int, default=3, help="runs per group")
    args = parser.parse_args()

    base_url, api_url = resolve_base_url()

    a_ok, a_n, a_avg = run("A", use_schema_in_prompt=False, n=args.n, api_url=api_url)
    b_ok, b_n, b_avg = run("B", use_schema_in_prompt=True, n=args.n, api_url=api_url)
    a_line = f"A (no schema in prompt): {a_ok}/{a_n}"
    b_line = f"B (schema in prompt): {b_ok}/{b_n}"
    a_line += f" | avg latency: {a_avg:.1f} ms" if a_avg is not None else " | avg latency: N/A"
    b_line += f" | avg latency: {b_avg:.1f} ms" if b_avg is not None else " | avg latency: N/A"
    print(a_line)
    print(b_line)
