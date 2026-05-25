---
name: text-summarizer
description: 文字摘要技能。當使用者要求摘要、總結或精簡一段文字時觸發，使用擷取式摘要邏輯產生精簡版本。
version: 1.0.0
author: Anti Team
tags:
  - text
  - summarize
  - 摘要
  - 總結
parameters:
  type: object
  required:
    - text
  properties:
    text:
      type: string
      description: 要進行摘要的原始文字
    max_length:
      type: integer
      default: 100
      description: 摘要最大字數
output:
  type: object
  properties:
    summary:
      type: string
      description: 摘要結果
    original_length:
      type: integer
      description: 原始文字字數
    summary_length:
      type: integer
      description: 摘要文字字數
---

# 文字摘要技能

## 使用時機

當使用者要求摘要、總結或精簡一段文字時觸發此技能，例如：

- 「幫我總結這段文字」
- 「這篇文章的重點是什麼？」
- 「用 50 個字摘要以下內容」

## 執行流程

1. 接收原始文字與最大字數限制
2. 使用句號（。.）、問號（？?）、驚嘆號（！!）分割句子
3. 依序取出句子，直到累計字數達到 max_length 上限
4. 回傳摘要結果與字數統計

## 注意事項

- 此技能使用擷取式摘要（extractive summarization），直接從原文中擷取句子
- 不進行語意理解或改寫，適合快速產生摘要
- 若原文字數少於 max_length，將回傳完整原文

## 回傳格式範例

```json
{
  "summary": "人工智慧正在改變我們的生活方式。從自動駕駛到智慧助理，AI 技術已深入日常。",
  "original_length": 350,
  "summary_length": 42
}
```
