"""
Agent × Skills 系統 — Pydantic 型別定義

定義所有資料模型，包含技能元資料、載入結果、執行結果、以及 Agent 事件串流。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# 技能相關模型
# ---------------------------------------------------------------------------

class SkillMetadata(BaseModel):
    """技能元資料（Stage 1 輕量載入）

    僅包含 SKILL.md YAML frontmatter 中的核心欄位，
    用於技能發現階段，不載入完整指令或 handler。
    """

    name: str = Field(..., description="技能唯一識別名稱")
    description: str = Field(..., description="技能描述（供 LLM 判斷何時觸發）")
    version: str = Field(default="1.0.0", description="技能版本")
    author: str | None = Field(default=None, description="作者")
    tags: list[str] = Field(default_factory=list, description="標籤")
    parameters: dict[str, Any] = Field(..., description="輸入參數 JSON Schema")
    output: dict[str, Any] | None = Field(default=None, description="輸出結構 JSON Schema")

    # 技能包在檔案系統中的根目錄路徑
    skill_dir: Path = Field(..., description="技能包目錄路徑")


class LoadedSkill(SkillMetadata):
    """完整載入的技能（Stage 2）

    在 SkillMetadata 基礎上增加完整指令文本與 handler 路徑。
    """

    instructions: str = Field(default="", description="SKILL.md 的 Markdown 指令內容")
    handler_path: Path = Field(..., description="scripts/handler.py 的完整路徑")


# ---------------------------------------------------------------------------
# 執行結果
# ---------------------------------------------------------------------------

class SkillResult(BaseModel):
    """技能執行結果"""

    success: bool = Field(..., description="是否執行成功")
    data: dict[str, Any] | None = Field(default=None, description="執行結果資料")
    error: str | None = Field(default=None, description="錯誤訊息（失敗時）")
    execution_time_ms: float | None = Field(default=None, description="執行耗時（毫秒）")
    skill_name: str = Field(..., description="技能名稱")


# ---------------------------------------------------------------------------
# Agent 事件串流（SSE 傳輸單位）
# ---------------------------------------------------------------------------

class AgentEvent(BaseModel):
    """Agent 處理過程中產生的事件。

    透過 SSE 串流傳送給前端，前端根據 type 渲染不同 UI 元素。
    """

    type: Literal["thinking", "skill_call", "skill_result", "response", "error"] = Field(
        ..., description="事件類型"
    )
    content: str | None = Field(default=None, description="文字內容（thinking / response / error）")
    skill_name: str | None = Field(default=None, description="技能名稱（skill_call / skill_result）")
    args: dict[str, Any] | None = Field(default=None, description="技能呼叫參數（skill_call）")
    result: SkillResult | None = Field(default=None, description="技能執行結果（skill_result）")


# ---------------------------------------------------------------------------
# API 請求/回應模型
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    """聊天 API 請求"""

    message: str = Field(..., description="使用者訊息")


class SkillInfo(BaseModel):
    """技能資訊（API 回傳用，不含內部路徑）"""

    name: str
    description: str
    version: str
    author: str | None = None
    tags: list[str] = []
    parameters: dict[str, Any] = {}
