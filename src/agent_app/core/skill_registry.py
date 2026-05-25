"""
技能註冊中心（Skill Registry）

負責 Stage 1 — 發現：掃描 skills/ 目錄，
僅讀取每個技能包 SKILL.md 的 YAML frontmatter，
建立輕量級索引供 Agent 查詢。
"""

from __future__ import annotations

import logging
from pathlib import Path

import frontmatter

from agent_app.models.schemas import SkillMetadata

logger = logging.getLogger(__name__)


class SkillRegistry:
    """技能註冊中心 — 管理所有已發現技能的索引。"""

    def __init__(self) -> None:
        self._skills: dict[str, SkillMetadata] = {}

    # ------------------------------------------------------------------
    # Stage 1: 發現
    # ------------------------------------------------------------------

    async def discover(self, skills_dir: Path) -> None:
        """掃描指定目錄，讀取所有 SKILL.md 的 YAML frontmatter 建立索引。

        Args:
            skills_dir: 技能包根目錄（例如 ./skills）
        """
        skills_dir = Path(skills_dir).resolve()
        if not skills_dir.is_dir():
            logger.warning("技能包目錄不存在：%s", skills_dir)
            return

        count = 0
        for skill_path in sorted(skills_dir.iterdir()):
            if not skill_path.is_dir():
                continue

            skill_md = skill_path / "SKILL.md"
            if not skill_md.exists():
                logger.debug("跳過 %s（無 SKILL.md）", skill_path.name)
                continue

            try:
                post = frontmatter.load(str(skill_md))
                metadata = SkillMetadata(
                    name=post.metadata.get("name", skill_path.name),
                    description=post.metadata.get("description", ""),
                    version=post.metadata.get("version", "1.0.0"),
                    author=post.metadata.get("author"),
                    tags=post.metadata.get("tags", []),
                    parameters=post.metadata.get("parameters", {}),
                    output=post.metadata.get("output"),
                    skill_dir=skill_path,
                )
                self._skills[metadata.name] = metadata
                count += 1
                logger.info("✅ 發現技能：%s（%s）", metadata.name, metadata.description[:50])
            except Exception as e:
                logger.error("❌ 載入技能 %s 失敗：%s", skill_path.name, e)

        logger.info("📋 共發現 %d 個技能包", count)

    # ------------------------------------------------------------------
    # 查詢
    # ------------------------------------------------------------------

    def find_by_name(self, name: str) -> SkillMetadata | None:
        """根據名稱查找技能。"""
        return self._skills.get(name)

    def list_all(self) -> list[SkillMetadata]:
        """回傳所有已註冊技能的元資料列表。"""
        return list(self._skills.values())

    @property
    def skill_names(self) -> list[str]:
        """所有已註冊技能的名稱。"""
        return list(self._skills.keys())

    # ------------------------------------------------------------------
    # 轉換為 OpenAI Function Calling 格式
    # ------------------------------------------------------------------

    def to_openai_tools(self) -> list[dict]:
        """將所有技能轉換為 OpenAI Chat Completions API 的 tools 格式。

        Returns:
            適用於 openai.chat.completions.create(tools=...) 的列表。
        """
        tools = []
        for skill in self._skills.values():
            # 確保 parameters 有基本結構
            params = skill.parameters.copy() if skill.parameters else {}
            if "type" not in params:
                params["type"] = "object"
            if "properties" not in params:
                params["properties"] = {}

            # OpenAI 要求 additionalProperties: false 搭配 strict mode
            params.setdefault("additionalProperties", False)

            # 確保所有 properties 都在 required 中（strict mode 需求）
            if "required" not in params:
                params["required"] = list(params.get("properties", {}).keys())

            tool = {
                "type": "function",
                "function": {
                    "name": skill.name,
                    "description": skill.description,
                    "parameters": params,
                    "strict": True,
                },
            }
            tools.append(tool)
        return tools
