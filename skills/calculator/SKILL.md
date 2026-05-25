---
name: calculator
description: 數學計算技能。當使用者要求進行數學運算或計算時觸發，支援基本四則運算及常見數學函數。
version: 1.0.0
author: Anti Team
tags:
  - math
  - calculator
  - 計算
  - 數學
parameters:
  type: object
  required:
    - expression
  properties:
    expression:
      type: string
      description: "數學運算式，例如 '123 * 456' 或 'sqrt(144)'"
output:
  type: object
  properties:
    result:
      type: number
      description: 計算結果
    expression:
      type: string
      description: 原始運算式
    steps:
      type: string
      description: 計算步驟說明（選填）
---

# 數學計算技能

## 使用時機

當使用者要求進行數學計算時觸發此技能，例如：

- 「幫我算 123 乘以 456」
- 「sqrt(144) 等於多少？」
- 「計算 sin(pi/4)」
- 「2 的 10 次方是多少？」

## 支援的運算

### 基本運算
- 加法：`+`
- 減法：`-`
- 乘法：`*`
- 除法：`/`
- 次方：`**`
- 取餘數：`%`

### 數學函數（來自 math 模組）
- `sqrt(x)` — 平方根
- `sin(x)`, `cos(x)`, `tan(x)` — 三角函數
- `log(x)`, `log10(x)`, `log2(x)` — 對數
- `abs(x)` — 絕對值
- `ceil(x)`, `floor(x)` — 上取整、下取整
- `pi`, `e` — 數學常數

## 回傳格式範例

```json
{
  "result": 56088,
  "expression": "123 * 456",
  "steps": "123 × 456 = 56088"
}
```
