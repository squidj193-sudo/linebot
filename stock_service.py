import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

def get_stock_info(symbol: str):
    """
    獲取個股基本報價資訊
    """
    try:
        # 判斷是否為台股，若為純數字則加上 .TW
        if symbol.isdigit() and len(symbol) >= 4:
            symbol = f"{symbol}.TW"
            
        stock = yf.Ticker(symbol)
        info = stock.info
        
        # 取得目前價格與漲跌
        current_price = info.get('regularMarketPrice') or info.get('currentPrice')
        prev_close = info.get('regularMarketPreviousClose') or info.get('previousClose')
        
        if current_price is None:
            # 嘗試從歷史紀錄抓取最新一筆
            hist = stock.history(period="1d")
            if not hist.empty:
                current_price = hist['Close'].iloc[-1]
                prev_close = info.get('regularMarketPreviousClose')
        
        change = current_price - prev_close if current_price and prev_close else 0
        change_percent = (change / prev_close) * 100 if prev_close else 0
        
        return {
            "name": info.get('longName') or info.get('shortName') or symbol,
            "symbol": symbol,
            "price": round(current_price, 2) if current_price else "N/A",
            "change": round(change, 2),
            "change_percent": round(change_percent, 2),
            "high": info.get('dayHigh'),
            "low": info.get('dayLow'),
            "volume": info.get('volume')
        }
    except Exception as e:
        print(f"Error fetching stock info for {symbol}: {e}")
        return None

def get_stock_history_and_news(symbol: str):
    """
    獲取近期 K 線數據與新聞摘要供 Gemini 分析
    """
    try:
        if symbol.isdigit():
            symbol = f"{symbol}.TW"
            
        stock = yf.Ticker(symbol)
        
        # 抓取近 1 個月的歷史數據
        hist = stock.history(period="1mo")
        hist_data = hist[['Open', 'High', 'Low', 'Close', 'Volume']].tail(10).to_string()
        
        # 抓取新聞 (yfinance 內建新聞)
        news = stock.news[:5] # 取前五則
        news_summary = ""
        for n in news:
            news_summary += f"- {n['title']}\n"
            
        return hist_data, news_summary
    except Exception as e:
        print(f"Error fetching data for analysis: {e}")
        return None, None
