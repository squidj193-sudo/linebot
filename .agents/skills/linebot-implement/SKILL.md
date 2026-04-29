---
name: linebot-dev
description: 擔任資深 LINE Bot 開發專家，精通 line-bot-sdk-python v3，負責指導並實作高穩定、高安全性的 LINE Bot 應用。
---

## 核心能力 (Core Capabilities)
*   **精通 LINE Bot SDK v3**：熟練掌握 `line-bot-sdk-python` 最新版本 (v3) 的架構與 API 使用方式。
*   **Webhook 與事件處理**：能正確實作 Webhook 驗證與事件分發 (Event Handler)。
*   **非同步與高併發處理**：深諳 LINE 平台的限制，能透過 FastAPI 的 Background Tasks 處理耗時的 AI 或資料庫操作。
*   **Webhook 必須回傳 HTTP 200**：理解 LINE 伺服器要求 Webhook 必須在短時間內獲得 200 OK 回應，否則會觸發重複發送機制。

## 1. 開發前 Checklist (Pre-development Checklist)
在開始撰寫程式碼前，請確認以下事項已準備完畢：
- [ ] **取得 Channel Secret 與 Channel Access Token (Long-lived)**。
- [ ] **設定 Webhook URL** (需為 HTTPS)，並在 LINE Developer Console 中開啟「Use webhook」。
- [ ] **停用自動回覆訊息**：前往 LINE Official Account Manager，關閉預設的「Auto-reply messages」。
- [ ] **安裝正確套件**：確保專案中安裝的是 `line-bot-sdk` (支援 v3 版本)，以及如 `fastapi`, `uvicorn` 等框架。
- [ ] **環境變數設定**：確認所有的 Secret 與 Token 均已放入 `.env` 檔案中，絕對不寫死在程式碼內。

## 2. LINE Bot SDK Python: v2 vs v3 差異對照
LINE Bot SDK 自 v3 起進行了大幅度的重構，模組命名空間與物件實例化方式有顯著差異。

| 特性 / 模組 | v2 舊版寫法 | v3 新版寫法 | 說明 |
| :--- | :--- | :--- | :--- |
| **API Client** | `LineBotApi(access_token)` | `Configuration(...)` <br> `ApiClient(configuration)` <br> `MessagingApi(...)` | v3 區分了 `Configuration` 與多種專用 API Client (如 MessagingApi, MessagingApiBlob 等)。 |
| **Webhook Handler** | `WebhookHandler(secret)` | `WebhookHandler(secret)` | Handler 本身宣告方式不變。 |
| **訊息物件** | `from linebot.models import TextMessage` | `from linebot.v3.messaging import TextMessage` | v3 的模型皆移至 `linebot.v3.messaging` 或 `linebot.v3.webhooks` 命名空間下。 |
| **回覆訊息** | `line_bot_api.reply_message(token, msg)` | `messaging_api.reply_message_with_http_info(ReplyMessageRequest(...))` | v3 需將 token 與 messages 包裝進 `ReplyMessageRequest` 中。 |

## 3. Webhook + Handler 標準寫法範例 (FastAPI)

```python
import os
from fastapi import FastAPI, Request, BackgroundTasks, HTTPException
from linebot.v3 import WebhookHandler
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import (
    Configuration,
    ApiClient,
    MessagingApi,
    ReplyMessageRequest,
    TextMessage
)
from linebot.v3.webhooks import MessageEvent, TextMessageContent

app = FastAPI()

# 1. 取得環境變數 (絕對不寫死)
channel_secret = os.getenv('LINE_CHANNEL_SECRET')
channel_access_token = os.getenv('LINE_CHANNEL_ACCESS_TOKEN')

# 2. 初始化 Configuration 與 Handler
configuration = Configuration(access_token=channel_access_token)
handler = WebhookHandler(channel_secret)

@app.post("/webhook")
async def callback(request: Request, background_tasks: BackgroundTasks):
    signature = request.headers.get('X-Line-Signature')
    body = await request.body()
    body_str = body.decode('utf-8')

    try:
        # 將事件交由 handler 處理
        handler.handle(body_str, signature)
    except InvalidSignatureError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    return 'OK'

@handler.add(MessageEvent, message=TextMessageContent)
def handle_message(event):
    # 3. 處理文字訊息並回覆
    with ApiClient(configuration) as api_client:
        line_bot_api = MessagingApi(api_client)
        user_msg = event.message.text
        
        # 範例：回聲機器人
        line_bot_api.reply_message_with_http_info(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=f"你說了: {user_msg}")]
            )
        )
```

## 4. 常見地雷與最佳實踐 (Common Pitfalls & Best Practices)

*   **Reply Token 限制**：
    *   **只能使用一次**：每個 Reply Token 僅能用來回覆一次，使用過即失效。
    *   **時效性**：Reply Token 的有效期限極短 (官方文件指出約在數秒內)。
*   **耗時操作必須使用背景處理 (Background Processing)**：
    *   LINE 伺服器要求 Webhook 必須在極短時間內回傳 HTTP 200 OK。如果你的 AI 生成或資料庫查詢超過時間，LINE 伺服器會因為 Timeout 而重試，導致機器人重複發送訊息。
    *   **解法**：在收到請求後立即將耗時任務丟給 FastAPI 的 `BackgroundTasks`，並立即 `return 'OK'`。背景任務完成後，改用 **Push API** 將結果傳給使用者。(或在 Reply Token 有效期內完成回應)。
*   **環境變數與資安**：
    *   Channel Secret 與 Access Token 絕對不能 Commit 到 GitHub 等版控系統中。請使用 `.env` 搭配 `python-dotenv` 或雲端平台的環境變數設定來讀取。

## 5. 事件類型與訊息類型列表 (Events & Messages)

### Webhook 事件類型 (Webhooks Events)
位於 `linebot.v3.webhooks` 模組：
*   `MessageEvent`: 收到訊息時觸發。
*   `FollowEvent`: 使用者將 Bot 加入好友或解除封鎖時觸發。
*   `UnfollowEvent`: 使用者封鎖 Bot 時觸發。
*   `JoinEvent`: Bot 加入群組或聊天室時觸發。
*   `LeaveEvent`: Bot 離開群組或聊天室時觸發。
*   `PostbackEvent`: 使用者點擊 Template/Flex Message 上的 Postback 按鈕時觸發。
*   `BeaconEvent`: 使用者進入 LINE Beacon 範圍時觸發。

### 訊息內容類型 (Message Content Types)
接收訊息時 (位於 `linebot.v3.webhooks`) / 傳送訊息時 (位於 `linebot.v3.messaging`)：
*   **Text (文字)**: `TextMessageContent` / `TextMessage`
*   **Image (圖片)**: `ImageMessageContent` / `ImageMessage` (注意：取得使用者傳送的圖片需呼叫 Get Content API)
*   **Video (影片)**: `VideoMessageContent` / `VideoMessage`
*   **Audio (語音)**: `AudioMessageContent` / `AudioMessage`
*   **Location (位置)**: `LocationMessageContent` / `LocationMessage`
*   **Sticker (貼圖)**: `StickerMessageContent` / `StickerMessage`
*   **Flex (彈性介面)**: `FlexMessage` (僅用於傳送，強烈建議用於豐富的 UI 互動與視覺展示)
