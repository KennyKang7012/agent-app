"""
天氣查詢技能 — handler

使用模擬資料提供天氣查詢結果。
支援多個常見城市的預設資料，若城市不在列表中則隨機產生合理數值。
支援攝氏（celsius）與華氏（fahrenheit）溫度單位轉換。
"""

import random
import hashlib

# 預設城市天氣資料（溫度為攝氏）
_CITY_DATA: dict[str, dict] = {
    # 亞洲
    "台北": {"temperature": 28, "condition": "多雲", "humidity": 75, "wind_speed": 12},
    "taipei": {"temperature": 28, "condition": "多雲", "humidity": 75, "wind_speed": 12},
    "東京": {"temperature": 24, "condition": "晴天", "humidity": 60, "wind_speed": 8},
    "tokyo": {"temperature": 24, "condition": "晴天", "humidity": 60, "wind_speed": 8},
    "首爾": {"temperature": 22, "condition": "陰天", "humidity": 55, "wind_speed": 15},
    "seoul": {"temperature": 22, "condition": "陰天", "humidity": 55, "wind_speed": 15},
    "香港": {"temperature": 30, "condition": "晴時多雲", "humidity": 80, "wind_speed": 10},
    "hong kong": {"temperature": 30, "condition": "晴時多雲", "humidity": 80, "wind_speed": 10},
    "上海": {"temperature": 26, "condition": "小雨", "humidity": 85, "wind_speed": 18},
    "shanghai": {"temperature": 26, "condition": "小雨", "humidity": 85, "wind_speed": 18},
    "新加坡": {"temperature": 32, "condition": "雷陣雨", "humidity": 90, "wind_speed": 6},
    "singapore": {"temperature": 32, "condition": "雷陣雨", "humidity": 90, "wind_speed": 6},
    # 歐洲
    "倫敦": {"temperature": 15, "condition": "陰天", "humidity": 70, "wind_speed": 20},
    "london": {"temperature": 15, "condition": "陰天", "humidity": 70, "wind_speed": 20},
    "巴黎": {"temperature": 18, "condition": "晴天", "humidity": 50, "wind_speed": 10},
    "paris": {"temperature": 18, "condition": "晴天", "humidity": 50, "wind_speed": 10},
    "柏林": {"temperature": 16, "condition": "多雲", "humidity": 65, "wind_speed": 14},
    "berlin": {"temperature": 16, "condition": "多雲", "humidity": 65, "wind_speed": 14},
    # 美洲
    "紐約": {"temperature": 20, "condition": "晴時多雲", "humidity": 55, "wind_speed": 16},
    "new york": {"temperature": 20, "condition": "晴時多雲", "humidity": 55, "wind_speed": 16},
    "洛杉磯": {"temperature": 25, "condition": "晴天", "humidity": 30, "wind_speed": 8},
    "los angeles": {"temperature": 25, "condition": "晴天", "humidity": 30, "wind_speed": 8},
    "舊金山": {"temperature": 17, "condition": "霧", "humidity": 78, "wind_speed": 22},
    "san francisco": {"temperature": 17, "condition": "霧", "humidity": 78, "wind_speed": 22},
    # 大洋洲
    "雪梨": {"temperature": 21, "condition": "晴天", "humidity": 45, "wind_speed": 12},
    "sydney": {"temperature": 21, "condition": "晴天", "humidity": 45, "wind_speed": 12},
}

# 隨機天氣狀況清單
_CONDITIONS = ["晴天", "多雲", "陰天", "小雨", "大雨", "雷陣雨", "晴時多雲", "霧"]


def _celsius_to_fahrenheit(celsius: float) -> float:
    """攝氏轉華氏"""
    return round(celsius * 9 / 5 + 32, 1)


def _generate_random_weather(city: str) -> dict:
    """
    為未知城市產生隨機但可重現的天氣資料。
    使用城市名稱的雜湊值作為亂數種子，確保同一城市每次查詢結果一致。
    """
    seed = int(hashlib.md5(city.encode()).hexdigest(), 16) % (2**32)
    rng = random.Random(seed)

    return {
        "temperature": rng.randint(-5, 40),
        "condition": rng.choice(_CONDITIONS),
        "humidity": rng.randint(20, 95),
        "wind_speed": rng.randint(0, 35),
    }


async def execute(params: dict) -> dict:
    """
    天氣查詢技能的執行入口。

    參數:
        params: 包含 city（城市名稱）與 unit（溫度單位）的字典

    回傳:
        包含 temperature, condition, humidity, wind_speed, city 的字典
    """
    city = params.get("city", "").strip()
    unit = params.get("unit", "celsius").strip().lower()

    if not city:
        raise ValueError("必須提供城市名稱（city 參數）")

    # 查找城市資料（不區分大小寫）
    city_lower = city.lower()
    weather = _CITY_DATA.get(city_lower)

    if weather is None:
        # 城市不在預設清單中，產生隨機資料
        weather = _generate_random_weather(city_lower)

    # 複製一份避免修改原始資料
    result = dict(weather)

    # 溫度單位轉換
    if unit == "fahrenheit":
        result["temperature"] = _celsius_to_fahrenheit(result["temperature"])

    # 加入城市名稱
    result["city"] = city

    return result
