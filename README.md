# LINE 對話摘要 DOCX 工具

將 LINE 官方匯出的聊天文字解析、交由明確設定的 OpenAI-compatible API 摘要，並輸出包含完整原始訊息的可編輯 Word 文件。程式不含 telemetry，也不會在未設定 LLM 時上傳資料。

## Windows 安裝

需要 Python 3.12。套件只從官方 PyPI 透過 pip 安裝：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## LLM 設定與執行

`LLM_BASE_URL` 應是含 `/v1` 的 API 根網址；程式會呼叫 `{base_url}/chat/completions`。

```powershell
$env:LLM_API_KEY="..."
$env:LLM_BASE_URL="https://api.example.com/v1"
$env:LLM_MODEL="model-name"

python app.py chat.txt
python app.py chat.txt --output output\report.docx
```

預設輸出為 `output\chat_summary.docx`。缺少任一 LLM 設定時會停止並顯示 `ERROR: LLM configuration is missing.`，不會改用其他服務。

## 桌面 UI（最簡單用法）

安裝完成後，直接雙擊：

```text
開啟_LINE摘要工具.bat
```

若 Windows 對中文批次檔名的處理有問題，也可雙擊功能相同的純英文入口 `start-ui.bat`。

啟動器使用 Windows 內建 PowerShell／.NET WinForms，不依賴 Python 的 Tkinter。在視窗中選擇 LINE `.txt`、指定 `.docx` 匯出位置，再選擇測試模式或正式 AI 摘要。測試模式預設開啟，不會連線；正式模式取消勾選後，需填入 API Key、Base URL 與 Model。這些欄位不會寫入檔案。

## 測試與本機 smoke test

測試不會呼叫付費 API：

```powershell
python -m pytest -q
python app.py tests\fixtures\sample_line.txt --fake
```

`--fake` 僅供測試與 smoke test，會產生固定摘要；請勿用於正式摘要。輸入依序嘗試 `utf-8-sig`、`utf-8`、`cp950`、`big5`，不會忽略無法解碼的位元組。

## 設計與限制

Parser、摘要 Provider、DOCX 產生器、驗證器及桌面 UI 彼此分離。現階段只實作 OpenAI-compatible Chat Completions 介面；未實作 Claude、Gemini、Ollama、資料庫、PDF 或 RAG。API 是否支援 `response_format: json_object` 由所選服務決定。
