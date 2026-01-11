# Structured Outputs 實驗

## 範圍說明
- 本實驗比較 Ollama 在 prompt 是否放 JSON schema 的差異。
- 同時驗證 Ollama compatibility + OpenAI API 的 JSON schema 固定輸出用法。

## 語言/版本
- Python（版本依實際環境為準）
- 模型：qwen2.5:7b

## 實驗 2.1：Ollama prompt 是否放 schema
### 目的
比較「prompt 放 schema」與「只用 format」的輸出一致性與成功率。

### 前置需求
- 已可呼叫 Ollama API
- 已準備 JSON schema 與測試 prompt

### 步驟
#### 1) 設定本機環境（本機執行）
- 先確認 VM 公網 IP 與 11434 可連線
- 本實驗在本機透過 VM IP 呼叫 Ollama

#### 2) 準備 Python 套件（本機執行）
```bash
uv init ab_schema_test
cd ab_schema_test
uv add requests jsonschema tqdm
```


#### 4) 執行 A/B 測試（本機執行）
```bash
uv run main.py
```

### 成功判斷
- A/B 皆能穩定回傳 JSON
- B 組（prompt 放 schema）通過率明顯高於 A 組

## 實驗 2.2：Ollama compatibility + OpenAI API JSON schema
### 目的
驗證 OpenAI API 的 JSON schema 輸出是否能固定格式回傳。

### 前置需求
- 具備 OpenAI API 可用的環境與金鑰
- 已準備 JSON schema 與測試 prompt

### 步驟
#### 1) 準備環境
```bash
cd 02-structured-outputs/openai_schema_test
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

#### 2) 設定環境變數
```bash
export OPENAI_API_KEY=...          # 必填
# 以下可選，若使用 OpenAI 相容端點：
# export OPENAI_BASE=https://api.openai.com/v1
# export OPENAI_MODEL=gpt-4o-mini-2024-07-18
```

#### 3) 執行測試
```bash
python main.py
```

### 成功判斷
- 待補（固定格式驗證與錯誤處理）

## 失敗排查
- 待補

## 參考連結
- 待補
