"""
LLM 客戶端封裝（LLM Client）

封裝 OpenAI Chat Completions API，提供：
- Function Calling / Tool Use 支援
- 串流回應（streaming）
- 將技能定義轉換為 OpenAI tools 格式
- 對話歷史管理
"""

from __future__ import annotations

import json
import logging
from typing import Any, AsyncGenerator

from openai import AsyncOpenAI
from openai.types.chat import (
    ChatCompletionMessageParam,
    ChatCompletionToolMessageParam,
)

logger = logging.getLogger(__name__)

# 系統提示詞 — 定義 Agent 的角色與行為
SYSTEM_PROMPT = """\
你是一個智能助手，擁有多種技能可以幫助使用者。

## 行為準則
1. 分析使用者的需求，判斷是否需要使用技能來回答。
2. 如果需要使用技能，請呼叫對應的 function（tool call）。
3. 根據技能的執行結果，用自然語言回覆使用者。
4. 如果不需要技能，直接用自然語言回答即可。
5. 回答請使用繁體中文。
6. 保持友善、專業的語氣。

## 注意事項
- 每次只呼叫一個技能
- 使用技能時，確保傳入正確的參數格式
- 如果技能執行失敗，請向使用者解釋並提供替代方案
"""


class LLMClient:
    """OpenAI Chat Completions API 封裝。"""

    def __init__(self, api_key: str, model: str = "gpt-4o") -> None:
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model
        self._conversation_history: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]

    # ------------------------------------------------------------------
    # 核心對話方法
    # ------------------------------------------------------------------

    async def chat_with_tools(
        self,
        user_message: str,
        tools: list[dict[str, Any]],
    ) -> AsyncGenerator[dict[str, Any], None]:
        """發送訊息給 LLM，支援 tool calling 與串流回應。

        這是一個 async generator，會依序產出以下事件：
        - {"type": "thinking", "content": str}     — LLM 的思考內容
        - {"type": "tool_call", "name": str, "args": dict} — 工具呼叫請求
        - {"type": "response", "content": str}     — 最終文字回應

        Args:
            user_message: 使用者訊息
            tools: OpenAI tools 定義列表

        Yields:
            事件字典
        """
        # 加入使用者訊息到對話歷史
        self._conversation_history.append(
            {"role": "user", "content": user_message}
        )

        # 呼叫 OpenAI API
        logger.info("🧠 呼叫 LLM（模型：%s）", self._model)

        response = await self._client.chat.completions.create(
            model=self._model,
            messages=self._conversation_history,
            tools=tools if tools else None,
            temperature=0.7,
        )

        choice = response.choices[0]
        message = choice.message

        # 情況 1：LLM 要求呼叫工具
        if message.tool_calls:
            # 將 assistant 訊息（含 tool_calls）加入歷史
            self._conversation_history.append(message)  # type: ignore[arg-type]

            for tool_call in message.tool_calls:
                fn = tool_call.function
                try:
                    args = json.loads(fn.arguments) if fn.arguments else {}
                except json.JSONDecodeError:
                    args = {}

                logger.info("🔧 LLM 呼叫工具：%s(%s)", fn.name, args)
                yield {
                    "type": "tool_call",
                    "id": tool_call.id,
                    "name": fn.name,
                    "args": args,
                }

        # 情況 2：LLM 直接回覆文字
        elif message.content:
            # 將 assistant 回覆加入歷史
            self._conversation_history.append(
                {"role": "assistant", "content": message.content}
            )
            yield {"type": "response", "content": message.content}

    # ------------------------------------------------------------------
    # 工具結果回饋
    # ------------------------------------------------------------------

    async def submit_tool_result(
        self,
        tool_call_id: str,
        result: str,
        tools: list[dict[str, Any]],
    ) -> AsyncGenerator[dict[str, Any], None]:
        """將工具執行結果回饋給 LLM，取得最終回應。

        Args:
            tool_call_id: 對應的 tool_call ID
            result: 工具執行結果（JSON 字串）
            tools: OpenAI tools 定義列表

        Yields:
            事件字典
        """
        # 將工具結果加入對話歷史
        tool_message: ChatCompletionToolMessageParam = {
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": result,
        }
        self._conversation_history.append(tool_message)

        # 再次呼叫 LLM 產生最終回應
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=self._conversation_history,
            tools=tools if tools else None,
            temperature=0.7,
        )

        choice = response.choices[0]
        message = choice.message

        if message.content:
            self._conversation_history.append(
                {"role": "assistant", "content": message.content}
            )
            yield {"type": "response", "content": message.content}

    # ------------------------------------------------------------------
    # 對話管理
    # ------------------------------------------------------------------

    def reset_conversation(self) -> None:
        """重置對話歷史（保留系統提示詞）。"""
        self._conversation_history = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        logger.info("🔄 對話歷史已重置")

    @property
    def history_length(self) -> int:
        """目前對話歷史的訊息數量。"""
        return len(self._conversation_history)
