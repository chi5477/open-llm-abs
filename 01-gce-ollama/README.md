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

#### 3) 透過 gcloud compute ssh 登入 VM（本機執行）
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

#### 7) 往下測對外服務（VM 內執行）
先在 VM 測一下，確認 Ollama 預設有監聽 11434。
```bash
curl http://127.0.0.1:11434/api/tags
```
期望回傳 model list，例如：
```
{"models":[{"name":"qwen:latest","model":"qwen:latest","modified_at":"2026-01-09T06:17:10.890785345Z","size":2330093361,"digest":"d53d04290064542e5f12ccfb0055785b7751264dc6bbb06c04c559c57e07496a","details":{"parent_model":"","format":"gguf","family":"qwen2","families":["qwen2"],"parameter_size":"4B","quantization_level":"Q4_0"}},{"name":"qwen2.5:7b","model":"qwen2.5:7b","modified_at":"2026-01-09T02:46:40.660218179Z","size":4683087332,"digest":"845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e","details":{"parent_model":"","format":"gguf","family":"qwen2","families":["qwen2"],"parameter_size":"7.6B","quantization_level":"Q4_K_M"}},{"name":"llama3.1:8b","model":"llama3.1:8b","modified_at":"2026-01-09T02:42:49.389532961Z","size":4920753328,"digest":"46e0c10c039e019119339687c3c1757cc81b9da49709a3b3924863ba87ca666e","details":{"parent_model":"","format":"gguf","family":"llama","families":["llama"],"parameter_size":"8.0B","quantization_level":"Q4_K_M"}}]}
```

#### 8) 建立防火牆開放 11434（本機執行）
筆者這邊是後來才建立防火牆，所以要重新 apply Terraform。理論上照流程做的同學不需要這步。
```bash
terraform plan
terraform apply
```

檢查一下（有 `targetTags: ["llm-internal"]` 就 OK）
```bash
gcloud compute firewall-rules describe allow-ollama-11434
gcloud compute instances list --filter="tags.items:llm-internal" --format="table(name, zone, tags.items)"
```

#### 9) 讓 Ollama 聽外部 IP（VM 內執行）
因為 Ollama 預設只聽 127.0.0.1：
```bash
ss -lntp | grep 11434
```
會看到：
```
LISTEN 0 4096 127.0.0.1:11434
```

所以要改成對外：
```bash
sudo systemctl edit ollama
```
輸入以下內容後存檔：
```
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
```
然後重開：
```bash
sudo systemctl daemon-reexec
sudo systemctl restart ollama
```

#### 10) 看一下 VM 公網 IP（VM 內執行）
```bash
curl ifconfig.me
```

#### 11) 本機端測試（本機執行）
```bash
curl http://<VM_PUBLIC_IP>:11434/api/tags
```
一樣回傳 model list 就搞定。

### 成功判斷
- Ollama 服務可啟動且無錯誤訊息
- 能成功拉取並執行 `llama3.1:8b`
- 能成功拉取 `qwen2.5:7b`
- 本機端可透過 `curl http://<VM_PUBLIC_IP>:11434/api/tags` 取得回應

## 失敗排查
- `ollama` 無法啟動時，先檢查服務狀態：`systemctl status ollama`
- 拉取模型失敗時，確認 VM 可對外連線
- 本機無法連線時，確認防火牆已開放 `11434/tcp` 且 VM 有公網 IP

## 參考連結
- https://docs.ollama.com/
