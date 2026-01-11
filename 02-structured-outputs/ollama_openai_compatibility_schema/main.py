import json
import os
from pathlib import Path
from datetime import datetime
import time
import argparse
from openai import OpenAI
from jsonschema import validate, ValidationError
from tqdm import trange

MODEL = "qwen2.5:7b"
LOG_DIR = Path(__file__).parent / "log"
LOG_DIR.mkdir(parents=True, exist_ok=True)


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
    v1 = base if base.endswith("/v1") or base.endswith("/v1/") else f"{base}/v1"
    v1 = v1 if v1.endswith("/") else f"{v1}/"
    return base, v1


SCHEMA = {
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

OPENAI_JSON_SCHEMA = {
    "name": "PeopleBatch",
    "schema": SCHEMA,
}

PROMPT = (
    "請產出 3 筆人員資料，每筆都有 name/age/city/role/skills/meta。"
    "請附上一段 notes，內容不超過 40 字。"
    "使用繁體中文內容；只回傳 JSON，符合 schema。"
)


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


def call_once(client: OpenAI, timeout: int = 120):
    start = time.perf_counter()
    res = client.responses.create(
        model=MODEL,
        input=PROMPT,
        response_format={"type": "json_schema", "json_schema": OPENAI_JSON_SCHEMA},
        timeout=timeout,
    )
    elapsed = time.perf_counter() - start
    try:
        text = res.output[0].content[0].text  # type: ignore[attr-defined]
    except Exception:
        text = json.dumps(res.model_dump(mode="json"), ensure_ascii=False)
    return text, elapsed


def run(label: str, n: int = 5):
    base_url, v1_url = resolve_base_url()
    client = OpenAI(base_url=v1_url, api_key="ollama")
    ok = 0
    total_ms = 0.0
    txt_path, jsonl_path = _open_session_logs(label, base_url, v1_url, n, timeout=120, retries=3)

    for i in trange(n, desc=label):
        attempt = 0
        last_err = None
        while attempt < 3:
            attempt += 1
            try:
                text, elapsed = call_once(client, timeout=120)
                try:
                    obj = json.loads(text)
                    validate(instance=obj, schema=SCHEMA)
                    ok += 1
                    total_ms += elapsed * 1000.0
                    valid = True
                except (json.JSONDecodeError, ValidationError):
                    valid = False

                _append_txt(txt_path, f"[{i}] elapsed_ms={elapsed*1000:.1f} valid={valid}")
                _append_jsonl(jsonl_path, {
                    "index": i,
                    "elapsed_ms": round(elapsed*1000.0, 1),
                    "valid": valid,
                    "raw": text,
                    "base_url": base_url,
                    "api_url": v1_url,
                })
                break
            except Exception as e:
                last_err = str(e)
                time.sleep(attempt)
                if attempt == 3:
                    _append_txt(txt_path, f"[{i}] error={last_err}")
                    _append_jsonl(jsonl_path, {
                        "index": i,
                        "error": last_err,
                        "base_url": base_url,
                        "api_url": v1_url,
                    })
    avg = (total_ms / ok) if ok else None
    print(f"{label}: {ok}/{n} | avg latency: {avg:.1f} ms" if avg else f"{label}: {ok}/{n} | avg latency: N/A")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OpenAI-compatible schema validation with session logs (env-only)")
    parser.add_argument("-n", type=int, default=5, help="runs")
    args = parser.parse_args()
    run("openai-compatibility", n=args.n)
