"""
FastAPI Web 伺服器

提供以下 API 端點：
- POST /api/chat  — 接收使用者訊息，以 SSE 串流回傳 AgentEvent
- GET  /api/skills — 列出所有已註冊技能
- POST /api/reset  — 重置 Agent 對話歷史
- GET  /api/health — 健康檢查

同時提供靜態檔案服務（public/ 目錄）。
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sse_starlette.sse import EventSourceResponse

from agent_app.core.agent import Agent
from agent_app.core.llm_client import LLMClient
from agent_app.core.skill_registry import SkillRegistry
from agent_app.models.schemas import ChatRequest, SkillInfo

logger = logging.getLogger(__name__)

# 全域 Agent 實例
_agent: Agent | None = None


def _get_agent() -> Agent:
    """取得全域 Agent 實例。"""
    if _agent is None:
        raise RuntimeError("Agent 尚未初始化")
    return _agent


# ------------------------------------------------------------------
# 應用程式生命週期
# ------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI 生命週期管理 — 啟動時初始化 Agent。"""
    global _agent

    # 載入環境變數
    load_dotenv()

    api_key = os.getenv("OPENAI_API_KEY", "")
    skills_dir = os.getenv("SKILLS_DIR", "./skills")
    model = os.getenv("OPENAI_MODEL", "gpt-4o")

    if not api_key or api_key == "sk-your-key-here":
        logger.warning("⚠️  未設定 OPENAI_API_KEY，Agent 將無法正常運作")
        logger.warning("⚠️  請複製 .env.example 為 .env 並填入你的 API Key")

    # 初始化技能註冊中心
    registry = SkillRegistry()
    await registry.discover(Path(skills_dir))

    # 初始化 LLM 客戶端
    llm = LLMClient(api_key=api_key, model=model)

    # 初始化 Agent
    _agent = Agent(registry=registry, llm=llm)
    logger.info("🚀 Agent 初始化完成，已載入 %d 個技能", len(registry.skill_names))

    yield

    # 清理（目前無需特別清理）
    logger.info("👋 伺服器關閉")


# ------------------------------------------------------------------
# FastAPI 應用
# ------------------------------------------------------------------

app = FastAPI(
    title="Agent × Skills 系統",
    description="智能體 Agent 搭載技能包 Skills 的互動系統",
    version="0.1.0",
    lifespan=lifespan,
)


# ------------------------------------------------------------------
# API 路由
# ------------------------------------------------------------------

@app.post("/api/chat")
async def chat(request: ChatRequest):
    """接收使用者訊息，以 SSE 串流回傳 AgentEvent。

    SSE 事件格式：
    - event: {type}
    - data: {AgentEvent JSON}
    """
    agent = _get_agent()

    async def event_generator():
        try:
            async for event in agent.process_message(request.message):
                yield {
                    "event": event.type,
                    "data": event.model_dump_json(exclude_none=True),
                }
        except Exception as e:
            logger.error("SSE 串流錯誤：%s", e)
            yield {
                "event": "error",
                "data": f'{{"type":"error","content":"串流錯誤：{str(e)}"}}',
            }

    return EventSourceResponse(event_generator())


@app.get("/api/skills")
async def list_skills() -> list[SkillInfo]:
    """列出所有已註冊技能的資訊。"""
    agent = _get_agent()
    return [
        SkillInfo(
            name=s.name,
            description=s.description,
            version=s.version,
            author=s.author,
            tags=s.tags,
            parameters=s.parameters,
        )
        for s in agent.registry.list_all()
    ]


@app.post("/api/reset")
async def reset_agent():
    """重置 Agent 對話歷史。"""
    agent = _get_agent()
    agent.reset()
    return {"status": "ok", "message": "對話歷史已重置"}


@app.get("/api/health")
async def health_check():
    """健康檢查。"""
    agent = _get_agent()
    return {
        "status": "healthy",
        "skills_count": len(agent.registry.skill_names),
        "skills": agent.registry.skill_names,
    }


# ------------------------------------------------------------------
# 靜態檔案 & 首頁
# ------------------------------------------------------------------

# 掛載 public 目錄作為靜態檔案
public_dir = Path(__file__).resolve().parent.parent.parent.parent / "public"


@app.get("/")
async def serve_index():
    """服務首頁 index.html。"""
    index_path = public_dir / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="index.html not found")
    return FileResponse(index_path)


# 靜態資源（CSS, JS 等）必須在路由之後掛載
app.mount("/static", StaticFiles(directory=str(public_dir)), name="static")
