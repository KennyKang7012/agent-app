"""
技能載入器（Skill Loader）

負責 Stage 2 & 3 的漸進式載入：
- Stage 2: 載入完整 SKILL.md 指令內容 + handler 模組路徑
- Stage 3: 按需載入 references/ 中的補充資源
"""

from __future__ import annotations

import logging
from pathlib import Path

import frontmatter

from agent_app.core.skill_registry import SkillRegistry
from agent_app.models.schemas import LoadedSkill, SkillMetadata

logger = logging.getLogger(__name__)


class SkillLoader:
    """技能載入器 — 按需載入完整技能定義與資源。"""

    def __init__(self, registry: SkillRegistry) -> None:
        self._registry = registry
        self._cache: dict[str, LoadedSkill] = {}

    # ------------------------------------------------------------------
    # Stage 2: 完整載入
    # ------------------------------------------------------------------

    async def load_full(self, skill_name: str) -> LoadedSkill:
        """載入完整的技能定義（SKILL.md 全文 + handler 路徑）。

        Args:
            skill_name: 技能名稱

        Returns:
            LoadedSkill: 包含完整指令與 handler 路徑的技能物件

        Raises:
            ValueError: 技能不存在或缺少必要檔案
        """
        # 檢查快取
        if skill_name in self._cache:
            logger.debug("從快取載入技能：%s", skill_name)
            return self._cache[skill_name]

        # 從 registry 取得元資料
        metadata: SkillMetadata | None = self._registry.find_by_name(skill_name)
        if metadata is None:
            raise ValueError(f"技能 '{skill_name}' 不存在於註冊中心")

        skill_dir = metadata.skill_dir

        # 讀取完整 SKILL.md
        skill_md_path = skill_dir / "SKILL.md"
        if not skill_md_path.exists():
            raise ValueError(f"技能 '{skill_name}' 缺少 SKILL.md")

        post = frontmatter.load(str(skill_md_path))
        instructions = post.content  # Markdown 內容（不含 YAML frontmatter）

        # 確認 handler 存在
        handler_path = skill_dir / "scripts" / "handler.py"
        if not handler_path.exists():
            raise ValueError(f"技能 '{skill_name}' 缺少 scripts/handler.py")

        # 建立 LoadedSkill
        loaded = LoadedSkill(
            name=metadata.name,
            description=metadata.description,
            version=metadata.version,
            author=metadata.author,
            tags=metadata.tags,
            parameters=metadata.parameters,
            output=metadata.output,
            skill_dir=metadata.skill_dir,
            instructions=instructions,
            handler_path=handler_path,
        )

        # 快取
        self._cache[skill_name] = loaded
        logger.info("📦 完整載入技能：%s", skill_name)
        return loaded

    # ------------------------------------------------------------------
    # Stage 3: 按需載入資源
    # ------------------------------------------------------------------

    async def load_resource(self, skill_name: str, resource_path: str) -> str:
        """按需載入技能包 references/ 目錄中的補充資源。

        Args:
            skill_name: 技能名稱
            resource_path: 相對於技能包目錄的資源路徑

        Returns:
            資源檔案的文字內容

        Raises:
            ValueError: 技能不存在或資源不存在
        """
        metadata = self._registry.find_by_name(skill_name)
        if metadata is None:
            raise ValueError(f"技能 '{skill_name}' 不存在")

        full_path = metadata.skill_dir / resource_path

        # 安全檢查：確保路徑在技能目錄內
        try:
            full_path.resolve().relative_to(metadata.skill_dir.resolve())
        except ValueError:
            raise ValueError(f"資源路徑 '{resource_path}' 超出技能目錄範圍")

        if not full_path.exists():
            raise ValueError(f"資源不存在：{resource_path}")

        return full_path.read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 快取管理
    # ------------------------------------------------------------------

    def clear_cache(self) -> None:
        """清除所有已載入技能的快取。"""
        self._cache.clear()
        logger.info("🗑️ 已清除技能載入快取")
