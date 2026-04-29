def get_stock_analysis_flex(info, ai_analysis):
    """
    產生股票分析的 Flex Message JSON (優化版)
    """
    # 判斷漲跌顏色與符號
    if info['change'] > 0:
        change_color = "#e74c3c" # 紅色
        change_prefix = "▲"
        trend_emoji = "📈"
    elif info['change'] < 0:
        change_color = "#2ecc71" # 綠色
        change_prefix = "▼"
        trend_emoji = "📉"
    else:
        change_color = "#888888"
        change_prefix = ""
        trend_emoji = "➖"

    flex_json = {
        "type": "bubble",
        "styles": {
            "header": {"backgroundColor": "#f8f9fa"},
            "footer": {"separator": True}
        },
        "header": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "text",
                    "text": f"🏢 {info['name']}",
                    "weight": "bold",
                    "size": "xl",
                    "color": "#2c3e50"
                },
                {
                    "type": "text",
                    "text": f"Code: {info['symbol']}",
                    "size": "xs",
                    "color": "#95a5a6",
                    "margin": "xs"
                }
            ]
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "spacing": "md",
            "contents": [
                {
                    "type": "box",
                    "layout": "horizontal",
                    "baseline_type": "bottom",
                    "contents": [
                        {
                            "type": "text",
                            "text": f"${info['price']}",
                            "size": "3xl",
                            "weight": "bold",
                            "color": "#111111",
                            "flex": 0
                        },
                        {
                            "type": "text",
                            "text": f"{trend_emoji} {change_prefix}{abs(info['change'])} ({info['change_percent']}%)",
                            "color": change_color,
                            "align": "end",
                            "size": "sm",
                            "weight": "bold",
                            "margin": "md"
                        }
                    ]
                },
                {
                    "type": "box",
                    "layout": "vertical",
                    "margin": "lg",
                    "spacing": "sm",
                    "contents": [
                        {
                            "type": "box",
                            "layout": "horizontal",
                            "contents": [
                                {"type": "text", "text": "最高價 ⬆️", "size": "sm", "color": "#7f8c8d"},
                                {"type": "text", "text": f"{info['high']}", "size": "sm", "color": "#2c3e50", "align": "end", "weight": "bold"}
                            ]
                        },
                        {
                            "type": "box",
                            "layout": "horizontal",
                            "contents": [
                                {"type": "text", "text": "最低價 ⬇️", "size": "sm", "color": "#7f8c8d"},
                                {"type": "text", "text": f"{info['low']}", "size": "sm", "color": "#2c3e50", "align": "end", "weight": "bold"}
                            ]
                        },
                        {
                            "type": "box",
                            "layout": "horizontal",
                            "contents": [
                                {"type": "text", "text": "成交量 📊", "size": "sm", "color": "#7f8c8d"},
                                {"type": "text", "text": f"{info['volume']:,}" if info['volume'] else "N/A", "size": "sm", "color": "#2c3e50", "align": "end", "weight": "bold"}
                            ]
                        }
                    ]
                },
                {
                    "type": "box",
                    "layout": "vertical",
                    "margin": "xl",
                    "backgroundColor": "#ebf5fb",
                    "paddingAll": "lg",
                    "cornerRadius": "lg",
                    "contents": [
                        {
                            "type": "text",
                            "text": "✨ Gemini AI 趨勢導航",
                            "weight": "bold",
                            "size": "md",
                            "color": "#2980b9"
                        },
                        {
                            "type": "text",
                            "text": f"{ai_analysis}",
                            "wrap": True,
                            "size": "sm",
                            "margin": "md",
                            "color": "#34495e",
                            "lineSpacing": "4px"
                        }
                    ]
                }
            ]
        },
        "footer": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "text",
                    "text": "💡 投資有風險，入市需謹慎。",
                    "size": "xxs",
                    "color": "#bdc3c7",
                    "align": "center"
                }
            ]
        }
    }
    return flex_json
