"""
技能執行器（Skill Executor）

負責：
1. 接收 LLM 的 tool call（技能名稱 + 參數）
2. 透過 SkillLoader 載入完整技能定義
3. 動態載入 handler.py 模組
4. 驗證參數並執行 handler 的 execute() 函式
5. 回傳結構化的 SkillResult
"""

from __future__ import annotations

import importlib.util
import logging
import time
from pathlib import Path
from types import ModuleType
from typing import Any

from agent_app.core.skill_loader import SkillLoader
from agent_app.models.schemas import SkillResult

logger = logging.getLogger(__name__)


class SkillExecutor:
    """技能執行器 — 動態載入並執行技能 handler。"""

    def __init__(self, loader: SkillLoader) -> None:
        self._loader = loader
        self._handler_cache: dict[str, ModuleType] = {}

    # ------------------------------------------------------------------
    # 核心執行方法
    # ------------------------------------------------------------------

    async def execute(self, skill_name: str, args: dict[str, Any]) -> SkillResult:
        """驗證參數 → 載入 handler → 執行 → 回傳結果。

        Args:
            skill_name: 技能名稱（對應 SKILL.md 中的 name 欄位）
            args: LLM 產生的呼叫參數

        Returns:
            SkillResult: 執行結果（成功或失敗）
        """
        start_time = time.perf_counter()

        try:
            # 1. 載入完整技能定義
            loaded_skill = await self._loader.load_full(skill_name)
            logger.info("⚡ 執行技能：%s，參數：%s", skill_name, args)

            # 2. 動態載入 handler 模組
            handler_module = self._load_handler_module(
                skill_name, loaded_skill.handler_path
            )

            # 3. 檢查 execute 函式是否存在
            if not hasattr(handler_module, "execute"):
                raise AttributeError(
                    f"技能 '{skill_name}' 的 handler.py 缺少 execute() 函式"
                )

            # 4. 執行 handler
            execute_fn = handler_module.execute
            result_data = await execute_fn(args)

            # 5. 確保回傳值是 dict
            if not isinstance(result_data, dict):
                result_data = {"result": result_data}

            elapsed_ms = (time.perf_counter() - start_time) * 1000

            return SkillResult(
                success=True,
                data=result_data,
                execution_time_ms=round(elapsed_ms, 2),
                skill_name=skill_name,
            )

        except Exception as e:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            logger.error("❌ 技能 '%s' 執行失敗：%s", skill_name, e)
            return SkillResult(
                success=False,
                error=str(e),
                execution_time_ms=round(elapsed_ms, 2),
                skill_name=skill_name,
            )

    # ------------------------------------------------------------------
    # Handler 模組動態載入
    # ------------------------------------------------------------------

    def _load_handler_module(self, skill_name: str, handler_path: Path) -> ModuleType:
        """動態載入 Python handler 模組。

        使用 importlib 從檔案路徑載入模組，並進行快取。

        Args:
            skill_name: 技能名稱（用作模組名稱前綴）
            handler_path: handler.py 的完整路徑

        Returns:
            載入的 Python 模組

        Raises:
            FileNotFoundError: handler.py 不存在
            ImportError: 模組載入失敗
        """
        # 檢查快取
        cache_key = str(handler_path)
        if cache_key in self._handler_cache:
            return self._handler_cache[cache_key]

        if not handler_path.exists():
            raise FileNotFoundError(f"Handler 不存在：{handler_path}")

        # 動態載入模組
        module_name = f"skill_handler_{skill_name}"
        spec = importlib.util.spec_from_file_location(module_name, handler_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"無法建立模組 spec：{handler_path}")

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # 快取
        self._handler_cache[cache_key] = module
        logger.debug("載入 handler 模組：%s → %s", skill_name, handler_path)
        return module

    # ------------------------------------------------------------------
    # 快取管理
    # ------------------------------------------------------------------

    def clear_handler_cache(self) -> None:
        """清除所有已載入的 handler 模組快取。"""
        self._handler_cache.clear()
        logger.info("🗑️ 已清除 handler 模組快取")
