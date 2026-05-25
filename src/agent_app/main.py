"""
Agent × Skills 系統 — 應用進入點

啟動 FastAPI + Uvicorn 開發伺服器。
"""

from __future__ import annotations

import logging
import os
import sys

import uvicorn
from dotenv import load_dotenv


def setup_logging() -> None:
    """設定日誌格式。"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s",
        datefmt="%H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    # 降低第三方套件的日誌等級
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def main() -> None:
    """應用程式進入點。"""
    setup_logging()
    load_dotenv()

    port = int(os.getenv("PORT", "3000"))

    logger = logging.getLogger(__name__)
    logger.info("=" * 60)
    logger.info("🤖 Agent × Skills 系統")
    logger.info("=" * 60)
    logger.info("🌐 啟動伺服器：http://localhost:%d", port)
    logger.info("📋 API 文件：http://localhost:%d/docs", port)
    logger.info("=" * 60)

    uvicorn.run(
        "agent_app.server.app:app",
        host="0.0.0.0",
        port=port,
        reload=True,
        reload_dirs=["src"],
    )


if __name__ == "__main__":
    main()
