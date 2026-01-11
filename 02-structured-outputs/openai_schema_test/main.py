import json
import time
from pathlib import Path
from typing import List

from openai import OpenAI
from pydantic import BaseModel
from jsonschema import validate, ValidationError
from tqdm import trange

# 指向 Ollama 的 OpenAI 相容端點
client = OpenAI(
    base_url='http://35.206.243.165:11434/v1/',
    api_key='ollama',  # required but ignored
)

class Step(BaseModel):
    explanation: str
    output: str

class MathReasoning(BaseModel):
    steps: List[Step]
    final_answer: str

LOG_DIR = Path(__file__).parent / "log"
LOG_DIR.mkdir(parents=True, exist_ok=True)


# 對應 MathReasoning 的 JSON schema，供本地驗證
MATH_SCHEMA = {
    "type": "object",
    "properties": {
        "steps": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "properties": {
                    "explanation": {"type": "string"},
                    "output": {"type": "string"},
                },
                "required": ["explanation", "output"],
                "additionalProperties": False,
            },
        },
        "final_answer": {"type": "string"},
    },
    "required": ["steps", "final_answer"],
    "additionalProperties": False,
}


def _write_log(label: str, idx: int, payload: dict):
    fname = LOG_DIR / f"{label.lower()}_{idx:03d}.json"
    try:
        with fname.open("w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def call_and_parse(prompt_sys: str, prompt_user: str, *, timeout: int = 60):
    start = time.perf_counter()
    res = client.responses.parse(
        model="qwen2.5:7b",
        input=[
            {"role": "system", "content": prompt_sys},
            {"role": "user", "content": prompt_user},
        ],
        text_format=MathReasoning,
        timeout=timeout,
    )
    elapsed = time.perf_counter() - start
    return res, elapsed


def run(label: str, n: int = 5):
    sys_prompt = "You are a helpful math tutor. Guide the user through the solution step by step."
    user_prompt = "how can I solve 8x + 7 = -23"
    ok = 0
    total_ms = 0.0
    for i in trange(n, desc=label):
        try:
            res, elapsed = call_and_parse(sys_prompt, user_prompt)
            parsed = res.output_parsed
            parsed_json = parsed.model_dump(mode="json")
            # 本地 JSON schema 驗證
            try:
                validate(instance=parsed_json, schema=MATH_SCHEMA)
                ok += 1
                total_ms += elapsed * 1000.0
                valid = True
            except ValidationError as ve:
                valid = False
                # 仍然寫入 log 以便比對
            _write_log(label, i, {
                "elapsed_ms": round(elapsed * 1000.0, 1),
                "raw": res.model_dump(mode="json"),
                "parsed": parsed_json,
                "valid": valid,
            })
        except Exception as e:
            _write_log(label, i, {"error": str(e)})
    avg = (total_ms / ok) if ok else None
    print(f"{label}: {ok}/{n} | avg latency: {avg:.1f} ms" if avg else f"{label}: {ok}/{n} | avg latency: N/A")


if __name__ == "__main__":
    run("openai-compat", n=5)
