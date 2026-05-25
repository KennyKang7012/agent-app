---
name: weather-lookup
description: 天氣查詢技能。當使用者詢問某個城市的天氣狀況時觸發，回傳溫度、天氣狀況、濕度與風速等資訊。
version: 1.0.0
author: Anti Team
tags:
  - weather
  - 天氣
  - 查詢
parameters:
  type: object
  required:
    - city
  properties:
    city:
      type: string
      description: 要查詢天氣的城市名稱，例如「台北」、「Tokyo」、「New York」
    unit:
      type: string
      enum:
        - celsius
        - fahrenheit
      default: celsius
      description: 溫度單位，攝氏（celsius）或華氏（fahrenheit）
output:
  type: object
  properties:
    temperature:
      type: number
      description: 溫度數值
    condition:
      type: string
      description: 天氣狀況描述，例如「晴天」、「多雲」、「小雨」
    humidity:
      type: number
      description: 濕度百分比（0-100）
    wind_speed:
      type: number
      description: 風速（公里/小時）
    city:
      type: string
      description: 查詢的城市名稱
---

# 天氣查詢技能

## 使用時機

當使用者提出與天氣相關的問題時觸發此技能，例如：

- 「台北今天天氣如何？」
- 「東京現在幾度？」
- 「紐約的天氣怎麼樣？」

## 執行流程

1. 接收使用者指定的城市名稱與溫度單位
2. 查詢該城市的天氣資料（模擬資料）
3. 根據指定的單位進行溫度轉換
4. 回傳完整的天氣資訊

## 回傳格式範例

```json
{
  "temperature": 28,
  "condition": "多雲",
  "humidity": 75,
  "wind_speed": 12,
  "city": "台北"
}
```
