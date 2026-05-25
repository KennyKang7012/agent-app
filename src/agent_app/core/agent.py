"""
智能體核心（Agent）

Agent 是整個系統的指揮中心，實作 ReAct 迴圈：
  Think → Act → Observe → Repeat

它串連 SkillRegistry、SkillLoader、SkillExecutor 和 LLMClient，
接收使用者訊息並以 AsyncGenerator 串流產出 AgentEvent。
"""

from __future__ import annotations

import json
import logging
from typing import AsyncGenerator

from agent_app.core.llm_client import LLMClient
from agent_app.core.skill_executor import SkillExecutor
from agent_app.core.skill_loader import SkillLoader
from agent_app.core.skill_registry import SkillRegistry
from agent_app.models.schemas import AgentEvent

logger = logging.getLogger(__name__)


class Agent:
    """智能體核心 — 串連所有元件，驅動 ReAct 迴圈。"""

    def __init__(self, registry: SkillRegistry, llm: LLMClient) -> None:
        self.registry = registry
        self._llm = llm
        self._loader = SkillLoader(registry)
        self._executor = SkillExecutor(self._loader)

    # ------------------------------------------------------------------
    # 主要入口
    # ------------------------------------------------------------------

    async def process_message(
        self, user_message: str
    ) -> AsyncGenerator[AgentEvent, None]:
        """處理使用者訊息，以串流方式產出事件。

        這是一個 ReAct 迴圈：
        1. 將使用者訊息送給 LLM（附帶所有技能定義）
        2. 如果 LLM 決定呼叫技能 → 執行技能 → 將結果回饋給 LLM
        3. LLM 產生最終自然語言回應

        Args:
            user_message: 使用者輸入的訊息

        Yields:
            AgentEvent: 處理過程中的各類事件
        """
        logger.info("📩 收到使用者訊息：%s", user_message[:100])

        # 1. 發出「思考中」事件
        yield AgentEvent(
            type="thinking",
            content="正在分析你的需求...",
        )

        # 取得所有技能的 OpenAI tools 定義
        tools = self.registry.to_openai_tools()

        try:
            # 2. 呼叫 LLM
            async for event in self._llm.chat_with_tools(user_message, tools):
                # 情況 A：LLM 要求呼叫技能
                if event["type"] == "tool_call":
                    skill_name = event["name"]
                    args = event["args"]
                    tool_call_id = event["id"]

                    # 發出「技能呼叫」事件
                    yield AgentEvent(
                        type="skill_call",
                        skill_name=skill_name,
                        args=args,
                    )

                    # 執行技能
                    logger.info("⚡ 執行技能：%s", skill_name)
                    result = await self._executor.execute(skill_name, args)

                    # 發出「技能結果」事件
                    yield AgentEvent(
                        type="skill_result",
                        skill_name=skill_name,
                        result=result,
                    )

                    # 將結果回饋給 LLM，取得最終回應
                    result_json = json.dumps(
                        result.model_dump(), ensure_ascii=False
                    )
                    async for follow_up in self._llm.submit_tool_result(
                        tool_call_id, result_json, tools
                    ):
                        if follow_up["type"] == "response":
                            yield AgentEvent(
                                type="response",
                                content=follow_up["content"],
                            )

                # 情況 B：LLM 直接回覆（不需要技能）
                elif event["type"] == "response":
                    yield AgentEvent(
                        type="response",
                        content=event["content"],
                    )

        except Exception as e:
            logger.error("❌ Agent 處理失敗：%s", e)
            yield AgentEvent(
                type="error",
                content=f"處理過程發生錯誤：{str(e)}",
            )

    # ------------------------------------------------------------------
    # 對話管理
    # ------------------------------------------------------------------

    def reset(self) -> None:
        """重置 Agent 狀態（對話歷史 + 快取）。"""
        self._llm.reset_conversation()
        self._loader.clear_cache()
        self._executor.clear_handler_cache()
        logger.info("🔄 Agent 已重置")
