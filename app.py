import os
from dotenv import load_dotenv
from fastapi import FastAPI, Request, BackgroundTasks, HTTPException
from linebot.v3 import WebhookHandler
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import (
    Configuration,
    ApiClient,
    MessagingApi,
    MessagingApiBlob,
    ReplyMessageRequest,
    TextMessage,
    ImageMessage,
    FlexMessage,
    FlexContainer
)
from linebot.v3.webhooks import MessageEvent, TextMessageContent, ImageMessageContent
import stock_service
import flex_templates
import json

import google.generativeai as genai

# 載入環境變數
load_dotenv()

app = FastAPI(title="AI Stock LINE Bot")

# 1. 取得環境變數 (避免寫死)
channel_secret = os.environ.get('LINE_CHANNEL_SECRET', '')
channel_access_token = os.environ.get('LINE_CHANNEL_ACCESS_TOKEN', '')
gemini_api_key = os.environ.get('GEMINI_API_KEY', '')

# 2. 初始化 Gemini 2.5 Flash
genai.configure(api_key=gemini_api_key)
gemini_model = genai.GenerativeModel("gemini-2.5-flash")

# 3. 初始化 LINE SDK Configuration 與 Handler
configuration = Configuration(access_token=channel_access_token)
handler = WebhookHandler(channel_secret)

@app.get("/")
def read_root():
    return {"message": "LINE Bot Server is running! Please set your webhook URL to /webhook"}

@app.post("/webhook")
@app.post("/callback")
async def callback(request: Request, background_tasks: BackgroundTasks):
    # 取得 LINE 平台傳遞的簽章
    signature = request.headers.get('X-Line-Signature')
    if not signature:
        print("錯誤：缺少 X-Line-Signature 標頭")
        raise HTTPException(status_code=400, detail="Missing signature")
    
    body = await request.body()
    body_str = body.decode('utf-8')

    try:
        # 將事件交由 handler 處理
        # 備註：如果是耗時的 AI 或 API 請求，應在此處或 handler 內部設計 BackgroundTasks
        handler.handle(body_str, signature)
    except InvalidSignatureError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    # 必須盡快回傳 200 OK，避免 LINE 伺服器 Timeout
    return 'OK'

@handler.add(MessageEvent, message=TextMessageContent)
def handle_message(event):
    """
    處理文字訊息事件：區分「個股查詢」與「一般聊天」
    """
    user_msg = event.message.text.strip()
    print(f"收到訊息: {user_msg}")
    
    # 意圖判斷：若為 4-6 位數字 (台/美股代碼)，則進入股票分析模式
    if user_msg.isdigit() and 4 <= len(user_msg) <= 6:
        analyze_stock(event, user_msg)
    else:
        # 一般聊天模式
        chat_with_gemini(event, user_msg)

def analyze_stock(event, symbol):
    """
    個股數據查詢與 AI 趨勢分析
    """
    try:
        # 1. 抓取即時數據
        info = stock_service.get_stock_info(symbol)
        if not info:
            reply_to_line(event.reply_token, [TextMessage(text=f"找不到股票代碼 {symbol} 的資訊，請確認輸入是否正確。")])
            return

        # 2. 抓取歷史數據與新聞
        hist, news = stock_service.get_stock_history_and_news(symbol)
        
        # 3. 呼叫 Gemini 進行分析
        prompt = f"""
        請分析股票 {info['name']} ({info['symbol']})。
        目前價格: {info['price']} ({info['change']} / {info['change_percent']}%)
        最近 10 日 K 線數據:
        {hist}
        
        相關新聞:
        {news}
        
        請根據以上資訊提供精簡的「趨勢分析」與「情緒判斷」。
        """
        response = gemini_model.generate_content(prompt)
        ai_analysis = response.text

        # 4. 組合回覆訊息 (使用 Flex Message)
        flex_contents = flex_templates.get_stock_analysis_flex(info, ai_analysis)
        
        reply_to_line(event.reply_token, [
            FlexMessage(
                alt_text=f"{info['name']} 股票分析報告",
                contents=FlexContainer.from_dict(flex_contents)
            )
        ])
        
    except Exception as e:
        print(f"Stock Analysis Error: {e}")
        reply_to_line(event.reply_token, [TextMessage(text="個股分析暫時出現問題，請稍後再試。")])

def chat_with_gemini(event, text):
    """
    一般 AI 聊天邏輯
    """
    try:
        response = gemini_model.generate_content(text)
        reply_to_line(event.reply_token, [TextMessage(text=response.text)])
    except Exception as e:
        print(f"Chat Error: {e}")
        reply_to_line(event.reply_token, [TextMessage(text="AI 暫時休息中，請稍後再試！")])

@handler.add(MessageEvent, message=ImageMessageContent)
def handle_image(event):
    """
    處理圖片事件：技術線圖辨識
    """
    try:
        with ApiClient(configuration) as api_client:
            line_bot_blob_api = MessagingApiBlob(api_client)
            message_content = line_bot_blob_api.get_message_content(event.message.id)
            
            # 將圖片轉為 bytes
            image_data = b""
            for chunk in message_content:
                image_data += chunk
            
            # 使用 Gemini 視覺分析
            response = gemini_model.generate_content([
                "這是一張股票技術線圖，請幫我分析其趨勢、支撐壓力位以及可能的買賣訊號。",
                {"mime_type": "image/jpeg", "data": image_data}
            ])
            
            reply_to_line(event.reply_token, [TextMessage(text=f"🖼️ 線圖分析結果：\n\n{response.text}")])
    except Exception as e:
        print(f"Image Analysis Error: {e}")
        reply_to_line(event.reply_token, [TextMessage(text="圖片分析失敗，請確保圖片清晰。")])

def reply_to_line(reply_token, messages):
    """
    封裝 LINE 回覆邏輯
    """
    with ApiClient(configuration) as api_client:
        line_bot_api = MessagingApi(api_client)
        line_bot_api.reply_message(
            ReplyMessageRequest(
                reply_token=reply_token,
                messages=messages
            )
        )
if __name__ == "__main__":
    import uvicorn
    # 允許直接執行 python main.py 啟動伺服器
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
