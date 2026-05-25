"""
文字摘要技能 — handler

使用擷取式摘要邏輯（extractive summarization）產生文字摘要。
不依賴外部 API 或 NLP 模型，以句子為單位從原文擷取，
直到累計字數達到指定的 max_length 上限。
"""

import re


def _split_sentences(text: str) -> list[str]:
    """
    將文字依句子結尾標點分割。

    支援的分隔符號：
    - 中文：句號（。）、問號（？）、驚嘆號（！）
    - 英文：句號（.）、問號（?）、驚嘆號（!）

    保留分隔符號在句子末尾，並移除空白句子。
    """
    # 使用正規表示式在句子結尾標點後分割，但保留標點符號
    # 先將文字按標點分割，標點保留在前一段
    parts = re.split(r'(?<=[。？！.?!])\s*', text)

    # 過濾空字串並去除前後空白
    sentences = [s.strip() for s in parts if s.strip()]

    # 如果沒有偵測到任何句子分隔符號，嘗試用換行符號分割
    if len(sentences) <= 1 and '\n' in text:
        sentences = [s.strip() for s in text.split('\n') if s.strip()]

    return sentences


def _count_chars(text: str) -> int:
    """
    計算文字字數。
    移除空白後計算字元數量。
    """
    return len(text.replace(" ", "").replace("\n", "").replace("\r", ""))


async def execute(params: dict) -> dict:
    """
    文字摘要技能的執行入口。

    參數:
        params: 包含 text（原始文字）與 max_length（最大字數）的字典

    回傳:
        包含 summary, original_length, summary_length 的字典
    """
    text = params.get("text", "").strip()
    max_length = params.get("max_length", 100)

    if not text:
        raise ValueError("必須提供要摘要的文字（text 參數）")

    # 確保 max_length 為正整數
    if not isinstance(max_length, int) or max_length <= 0:
        max_length = 100

    # 計算原始文字字數
    original_length = _count_chars(text)

    # 如果原文字數不超過上限，直接回傳原文
    if original_length <= max_length:
        return {
            "summary": text,
            "original_length": original_length,
            "summary_length": original_length,
        }

    # 分割句子
    sentences = _split_sentences(text)

    # 依序擷取句子，直到達到字數上限
    selected_sentences: list[str] = []
    current_length = 0

    for sentence in sentences:
        sentence_length = _count_chars(sentence)

        # 如果加入這個句子後會超過上限
        if current_length + sentence_length > max_length:
            # 如果還沒有任何句子被選取，至少選取第一個句子
            if not selected_sentences:
                selected_sentences.append(sentence)
                current_length += sentence_length
            break

        selected_sentences.append(sentence)
        current_length += sentence_length

    # 組合摘要
    summary = "".join(selected_sentences)
    summary_length = _count_chars(summary)

    return {
        "summary": summary,
        "original_length": original_length,
        "summary_length": summary_length,
    }
