# W11 作業：股票 AI 分析 LINE Bot (Gemini 2.5 Flash)

> **GitHub Repo**: [(https://github.com/squidj193-sudo/linebot)]

---

## 專案簡介
這是一個整合了 **LINE Messaging API** 與 **Google Gemini 2.5 Flash** 的智慧理財助手。它能即時查詢台/美股報價，並結合歷史 K 線數據與新聞，由 AI 生成專業的趨勢分析報告。

### 核心功能
- 📈 **即時股價分析**：輸入股票代碼（如 `2330`, `AAPL`）即可獲得 AI 分析卡片。
- 🖼️ **技術線圖辨識**：傳送 K 線截圖，由 Gemini 進行視覺化趨勢判讀。
- 💬 **AI 智慧聊天**：內建 Gemini 2.5 Flash，提供流暢的理財對話。
- 💎 **精美 Flex Message**：結構化展示股價、漲跌幅與 AI 建議。

---

## 專案結構

```
linebot/
├── .agents/
│   └── skills/
│       ├── prd/SKILL.md
│       ├── linebot-implement/SKILL.md
│       └── commit/SKILL.md
├── docs/
│   └── PRD.md
├── app.py
├── stock_service.py
├── flex_templates.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 啟動方式

```bash
# 1. 建立並啟動虛擬環境
python -m venv venv
.\venv\Scripts\activate

# 2. 安裝套件
pip install -r requirements.txt

# 3. 設定環境變數 (.env)
# 填入 LINE_CHANNEL_SECRET, LINE_CHANNEL_ACCESS_TOKEN, GEMINI_API_KEY

# 4. 啟動伺服器
python app.py

# 5. 啟動 ngrok 並設定 Webhook
ngrok http 8000
```

---

## 心得報告

**姓名**：[江庭翔]  
**學號**：[D1188863]

**Q1. 你在 `/linebot-implement` Skill 的「注意事項」寫了哪些規則？為什麼這樣寫？**

> 1. **必須立即回傳 HTTP 200 OK**：LINE Webhook 有嚴格的超時機制，若不立即回應會造成訊息重複發送。
> 2. **環境變數管理**：嚴禁將 Secret/Token 寫死在程式碼中，確保資安與部署彈性。
> 3. **區分文字意圖與多模態處理**：為了同時支援「輸入代碼」與「上傳圖片」，Skill 中規範了不同 Event Handler 的處理邏輯。
> 4. **錯誤處理與詳細日誌**：針對簽章驗證失敗 (400) 或 API 呼叫失敗進行 Log 記錄，方便本地偵錯。

---

**Q2. 你的 Skill 第一次執行後，AI 產出的程式直接能跑嗎？需要修改哪些地方？修改後有沒有更新 Skill？**

> 大部分功能可以直接運行，但有幾個細節需要手動調整：
> 1. **路由路徑**：初期在 `/webhook` 與 `/callback` 之間有混淆，後來在 Skill 中加入了同時支援兩者的規範。
> 2. **例外捕捉**：最初漏掉了 `X-Line-Signature` 缺失時的處理，導致程式崩潰，修正後已將此邏輯同步回 Skill。
> 3. **Flex Message 美化**：原產出為純文字，後來手動設計了 Flex 模板並更新到專案中。

---

**Q3. 你遇到什麼問題是 AI 沒辦法自己解決、需要你介入處理的？**

> 1. **ngrok 通道管理**：ngrok 每次重啟後網址都會變動，這需要人工去 LINE Developer Console 重新設定 Webhook URL。
> 2. **本地環境變數配置**：API Key 的申請與 `.env` 的建立需要使用者親自操作。
> 3. **SDK 版本相依性**：雖然 Skill 指定了 v3，但環境中若存在舊版殘留，仍需人工清理 venv。

---

**Q4. 如果你要把這個 LINE Bot 讓朋友使用，你還需要做什麼？**

> 1. **正式部署**：將後端部署到雲端伺服器 (如 Render, AWS 或 GCP)，解決 ngrok 網址不穩定的問題。
> 2. **資料庫持久化**：加入 SQLite 或 PostgreSQL 紀錄使用者的對話歷史或自選股。
> 3. **圖文選單 (Rich Menu)**：製作直覺的選單按鈕，讓使用者不用記指令也能查詢股票。