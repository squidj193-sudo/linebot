# 系統架構設計文件 (Architecture Design Document)：AI 股票分析 LINE Bot

## 1. 系統總覽 (System Overview)
* **設計目標：** 建立一個高可用、低延遲的 LINE Bot 後端系統，能夠即時處理使用者的文字與圖片訊息，並有效整合外部財經 API 與 Google Gemini 大型語言模型，提供精確的理財分析。
* **架構風格：** 採用**無狀態服務架構 (Stateless Service)**，以單體架構 (Monolith) 進行初期 MVP 開發。結合 FastAPI 的非同步 (Asynchronous) 特性，能有效處理 LINE Webhook 突發的高併發請求，且便於未來容器化 (Docker) 擴展。

## 2. 技術選型 (Technology Stack)
* **後端框架 (Backend)：** 
  * 語言：`Python 3.11+`
  * Web 框架：`FastAPI` (原生支援 async/await，提供自動化 OpenAPI 產出)
  * LINE SDK：`line-bot-sdk-python`
* **外部整合 API (External APIs)：**
  * AI 模型：`Google Gemini 2.5 Flash API` (透過 `google-generativeai` 套件)
  * 股市資料：`yfinance` (即時/歷史報價) 或台灣市場專用 API
  * 新聞資料：`Google News RSS` 解析或其他新聞 API
* **資料庫 (Database)：**
  * `PostgreSQL`：用於儲存使用者資料、偏好設定與操作日誌。
  * `Redis` (選用)：初期若考量成本可先用記憶體快取 (In-memory Cache)，後續導入 Redis 用於快取頻繁查詢的股價資料與管理對話上下文 (Context Tracking)。
* **其他 (Others)：** 
  * 部署平台：Google Cloud Run 或 Render (支援 Docker 部署)。
  * 圖片暫存：記憶體暫存 (`io.BytesIO`) 或上傳至 Google Cloud Storage。

## 3. 系統架構圖 (System Architecture Diagram)

```mermaid
graph TD
    User([使用者]) -- 傳送訊息/圖片 --> LINE(LINE Platform)
    LINE -- Webhook (HTTPS POST) --> FastAPI(FastAPI Server)
    
    subgraph Backend [Backend Service (FastAPI)]
        Router[Webhook Router]
        MsgHandler[Message Handler]
        Intents[Intent Classifier / Router]
        
        Router --> MsgHandler
        MsgHandler --> Intents
        
        Intents -- 1. 股價查詢 --> FinanceService(Finance Service)
        Intents -- 2. 趨勢分析 --> AnalysisService(Analysis Service)
        Intents -- 3. 圖片分析 --> VisionService(Vision Service)
        Intents -- 4. 一般聊天 --> ChatService(Chat Service)
    end
    
    FinanceService -- 獲取股價 --> YFinance(yfinance / Stock APIs)
    AnalysisService -- 1. 獲取股價 --> YFinance
    AnalysisService -- 2. 獲取新聞 --> News(News API)
    AnalysisService -- 3. 請求分析 --> Gemini(Gemini 2.5 Flash API)
    VisionService -- 傳送圖片與 Prompt --> Gemini
    ChatService -- 傳送上下文 --> Gemini
    
    Backend -. 儲存對話紀錄/使用者偏好 .-> DB[(PostgreSQL)]
    Backend -. 快取股價資料 .-> Redis[(Redis Cache)]
```

## 4. 資料模型設計 (Data Model Design)

初期 MVP 階段建議使用輕量化的實體關聯設計。

**1. 使用者資料表 (users)**
| 欄位名稱 | 類型 | 描述 |
|---|---|---|
| `id` | UUID (PK) | 內部使用者 ID |
| `line_user_id` | String (Unique) | LINE 平台提供的 User ID |
| `created_at` | Timestamp | 加入好友的時間 |
| `status` | String | 狀態 (active, blocked) |

**2. 對話上下文紀錄 (chat_history) - 用於短期記憶**
| 欄位名稱 | 類型 | 描述 |
|---|---|---|
| `id` | UUID (PK) | 紀錄 ID |
| `line_user_id` | String (FK) | 關聯使用者 |
| `role` | String | 角色 (user 或 model) |
| `content` | Text | 訊息內容 |
| `created_at` | Timestamp | 訊息發生時間 |

## 5. 核心流程與 API (Core Flows & APIs)

### 核心業務邏輯時序圖 (多模態圖片分析與新聞趨勢分析)

```mermaid
sequenceDiagram
    participant U as User
    participant L as LINE Platform
    participant F as FastAPI Server
    participant API as Stock/News API
    participant G as Gemini API
    
    U->>L: 傳送訊息 ("分析 2330" 或 傳送線圖圖片)
    L->>F: Webhook POST /api/webhook
    
    alt 文字意圖：趨勢分析
        F->>API: 獲取 2330 近期報價與 24H 新聞
        API-->>F: 回傳數據與新聞摘要
        F->>G: 傳送系統 Prompt + 數據 + 新聞
        G-->>F: 回傳 AI 趨勢分析結果
    else 圖片意圖：技術線圖分析
        F->>L: 請求下載圖片 (Get Content API)
        L-->>F: 回傳圖片 Binary Data
        F->>G: 傳送圖片 Data + 分析 Prompt
        G-->>F: 回傳視覺分析見解
    end
    
    F->>L: Reply Message (傳送 Flex Message)
    L-->>U: 顯示精美的分析卡片
```

### API 規格
* **Endpoint:** `POST /api/webhook`
* **用途:** 接收來自 LINE 平台的訊息事件。
* **Request:** LINE Webhook Event JSON。
* **Response:** `200 OK` (為了滿足 LINE 的要求，必須盡快回覆 200，若有耗時任務需使用 Background Tasks 非同步處理)。

## 6. 部署與基礎設施 (Deployment & Infrastructure)
* **伺服器架構：** 使用 **Docker** 將 FastAPI 應用程式容器化。部署目標首選 **Google Cloud Run** 或 **Render**，因為它們支援自動擴展 (Auto-scaling)，可以輕鬆應對突發的流量。
* **靜態資源與圖片：** 使用者上傳的圖片不需要永久保存，可以直接於記憶體中轉換格式後拋給 Gemini API；若遇到大小限制，則暫存於 Google Cloud Storage 中並設定 1 天後自動刪除 (Lifecycle Rule)。

## 7. 非功能性需求與安全性 (Non-functional & Security)
* **非同步處理 (Asynchronous Processing)：** 
  * **問題：** 呼叫財經 API 與 Gemini API 可能需要數秒時間，若超過 LINE Webhook 的等待時間，LINE 伺服器會認為失敗並可能重試，導致重複發送訊息。
  * **解決方案：** 收到 Webhook 後，利用 FastAPI 的 `BackgroundTasks` 將耗時的 AI 分析丟入背景執行，並立即回傳 `200 OK` 給 LINE。背景任務完成後，使用 LINE 的 `Push API` 或 `Reply API` (如果在時效內) 將結果傳送給使用者。
* **快取策略 (Caching)：** 
  * 股市報價資料在短時間內 (如 1-5 分鐘) 不需要頻繁向外部 API 重複請求，可使用 FastAPI 的記憶體快取套件 (如 `asyncache` 或 `cachetools`) 來降低外部 API 的負擔並提升回應速度。
* **安全性考量：**
  * **Webhook 驗證：** 必須驗證 `X-Line-Signature` 標頭，確保請求確實來自 LINE 平台，防止惡意呼叫。
  * **環境變數：** API 金鑰 (LINE Channel Secret/Token, Gemini API Key) 絕對不寫入程式碼中，而是透過 `.env` 與平台的環境變數 (Environment Variables) 進行管理。
