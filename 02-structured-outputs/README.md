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
uv sync
```

#### 3) 設定環境變數並執行（本機）
本實驗依賴 [01-gce-ollama（Lab 01）](../01-gce-ollama/README.md) 已完成且可對外連線。
```bash
export OLLAMA_BASE_URL=http://<VM_PUBLIC_IP>:11434
uv run main.py -n 5
```

輸出與紀錄
- 每次呼叫會寫入 `02-structured-outputs/ab_schema_test/log/`，含 raw/valid/elapsed_ms。
- 指令選項：`-n` 控制每組執行次數（預設 3）。

### 成功判斷
- A/B 皆能穩定回傳 JSON
- B 組（prompt 放 schema）通過率明顯高於 A 組


## 實驗 2.2：Ollama compatibility + JSON schema（env-only）
### 目的
透過 Ollama 的 OpenAI-compatible 端點，使用 JSON schema 取得固定格式的 JSON，並以本地 validator 驗證通過。

### 前置需求
- 本實驗依賴 [01-gce-ollama（Lab 01）](../01-gce-ollama/README.md#%E5%A4%B1%E6%95%97%E6%8E%92%E6%9F%A5) 已完成且可對外連線。

### 步驟
#### 1) 準備環境
```bash
cd 02-structured-outputs/ollama_openai_compatibility_schema
uv sync
```

#### 2) 設定環境變數與執行
```bash
export OLLAMA_BASE_URL=http://<VM_PUBLIC_IP>:11434
uv run main.py -n 5
```

輸出與紀錄
- 每次呼叫會寫入 `02-structured-outputs/ollama_openai_compatibility_schema/log/`，產生：
  - `<label>_YYYYMMDD_HHMMSS.txt`：session 概要（base/api url、model、n、timeout/retries）與逐回合摘要
  - `<label>_YYYYMMDD_HHMMSS.jsonl`：每回合一行，包含 raw/valid/elapsed_ms/base_url/api_url
- 指令選項：`-n` 控制執行次數（預設 5）。

### 成功判斷
- 至少一筆回合通過 JSON schema 驗證（valid=true），且產生對應日誌。

## 失敗排查
- 待補

## 參考連結
- Ollama Structured Outputs：https://docs.ollama.com/capabilities/structured-outputs
- Ollama OpenAI Compatibility：https://docs.ollama.com/api/openai-compatibility
- OpenAI Structured Outputs Guide：https://platform.openai.com/docs/guides/structured-outputs
