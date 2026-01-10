# GCE + Ollama 實驗

## 範圍說明
- 本實驗以 GCE + Ollama 建立開源 LLM 的最小可行流程。

## 語言/版本
- Ubuntu 22.04 LTS
- Ollama（版本依實際安裝為準）

## 實驗 1.1：GCE + Ollama 最小流程
### 目的
建立可重現的基礎配置與驗證流程。

### 前置需求
- 可用的 GCP 專案與計費帳戶
- 具備建立 Compute Engine 的權限
- 確保 Terraform 能透過 Application Default Credentials 登入
- 本實驗以建立 Service Account JSON 供應用程式授權為前提

### 步驟
#### 1) 安裝 Terraform（依官方文件）
```bash
wget -O - https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(grep -oP '(?<=UBUNTU_CODENAME=).*' /etc/os-release || lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install terraform
```

#### 2) 安裝 VS Code Extension
- HashiCorp Terraform

#### 3) 透過 gcloud compute ssh 登入 VM（GCE）
- 進入 VM 後開始安裝 Ollama 與模型
```bash
gcloud compute ssh llm-cpu
```

#### 4) 安裝 Ollama（VM 內執行）
```bash
sudo apt-get update -y
sudo apt-get install -y curl ca-certificates

curl -fsSL https://ollama.com/install.sh | sh
sudo systemctl enable ollama
sudo systemctl start ollama
```

#### 5) 測試模型（VM 內執行）
```bash
ollama pull llama3.1:8b
ollama run llama3.1:8b
```

範例輸出：
```
>>> hello
Is there something I can help you with, or would you like to chat?
```

#### 6) 下載 Qwen 模型（VM 內執行）
```bash
ollama pull qwen2.5:7b
```

### 成功判斷
- Ollama 服務可啟動且無錯誤訊息
- 能成功拉取並執行 `llama3.1:8b`
- 能成功拉取 `qwen2.5:7b`

## 失敗排查
- `ollama` 無法啟動時，先檢查服務狀態：`systemctl status ollama`
- 拉取模型失敗時，確認 VM 可對外連線

## 參考連結
- https://docs.ollama.com/
