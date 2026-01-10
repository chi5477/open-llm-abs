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
- 確保terraform 能透過application登入，本實驗透過建立SA json提供給application auth使用

### 步驟
#### 安裝terraform (https://developer.hashicorp.com/terraform/install)
wget -O - https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(grep -oP '(?<=UBUNTU_CODENAME=).*' /etc/os-release || lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install terraform
#### 安裝vscode extension - HashiCorp Terraform
#### 透過 gcloud compute ssh登入vm(GCE)
安裝ollma、qwen
sudo apt-get update -y
sudo apt-get install -y curl ca-certificates

# 安裝 Ollama
curl -fsSL https://ollama.com/install.sh | sh
# 安裝腳本會自動做以下兩件事
systemctl enable ollama
systemctl start ollama



拉個小的用用看
ollama pull llama3.1:8b
ollama run llama3.1:8b

CHI@llm-cpu:~$ ollama run llama3.1:8b
>>> hello
Is there something I can help you with, or would you like to chat?

ollama pull qwen2.5:7b




### 成功判斷
- 待補

## 失敗排查
- 待補

## 參考連結
https://docs.ollama.com/
