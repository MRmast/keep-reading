"""Skill Registry - Markdown-based skill definitions with progressive disclosure

Skills are defined as .md files with YAML front matter.
Progressive disclosure levels:
  L1 (index):   name + description + tags          — fast matching
  L2 (manifest): full front matter (params, schema) — LLM parameter filling
  L3 (full):     complete markdown content          — execution
"""
import importlib
import os
from dataclasses import dataclass, field
from typing import Any

import yaml

from infrastructure.logging import get_logger

_logger = get_logger(__name__)


@dataclass
class SkillResult:
    success: bool
    data: dict = field(default_factory=dict)
    message: str = ""


@dataclass
class SkillMD:
    """Parsed Markdown skill definition"""
    name: str
    description: str
    version: str
    tags: list[str] = field(default_factory=list)
    required_tools: list[str] = field(default_factory=list)
    input_schema: list[dict] = field(default_factory=list)
    output_schema: dict = field(default_factory=dict)
    executor: str = ""          # module path like "skills.executors.arxiv_crawl:execute"
    raw_markdown: str = ""      # markdown body (L3)
    raw_front_matter: str = ""  # raw YAML front matter


class SkillRegistry:
    """Skill registry - discovers .md skills, supports progressive disclosure"""

    def __init__(self):
        self._skills: dict[str, SkillMD] = {}
        self._context: dict = {}

    def set_context(self, context: dict) -> None:
        """Inject runtime context (repositories, services) available to skill executors"""
        self._context = context

    def discover(self, package_dir: str = "skills") -> None:
        """Scan .md files in package_dir, parse front matter only (L1/L2, lightweight)"""
        base = os.path.dirname(os.path.dirname(__file__))
        skills_path = os.path.join(base, package_dir)
        if not os.path.exists(skills_path):
            _logger.warning("[SkillRegistry] Skills path not found: %s", skills_path)
            return

        for fname in os.listdir(skills_path):
            if not fname.endswith(".md"):
                continue
            fpath = os.path.join(skills_path, fname)
            try:
                skill = self._parse_md(fpath)
                if skill.name:
                    self._skills[skill.name] = skill
                    _logger.info("[SkillRegistry] Discovered: %s (executor=%s)", skill.name, skill.executor or "prompt")
            except Exception as e:
                _logger.warning("[SkillRegistry] Failed to parse %s: %s", fname, e)

    @staticmethod
    def _parse_md(fpath: str) -> SkillMD:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()

        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                front_matter = parts[1].strip()
                body = parts[2].strip()
                meta = yaml.safe_load(front_matter) or {}
                return SkillMD(
                    name=meta.get("name", ""),
                    description=meta.get("description", ""),
                    version=meta.get("version", "1.0"),
                    tags=meta.get("tags", []),
                    required_tools=meta.get("required_tools", []),
                    input_schema=meta.get("input_schema", []),
                    output_schema=meta.get("output_schema", {}),
                    executor=meta.get("executor", ""),
                    raw_markdown=body,
                    raw_front_matter=front_matter,
                )

        # No front matter fallback
        return SkillMD(name="", description="", version="1.0", raw_markdown=content)

    def get(self, name: str) -> SkillMD:
        if name not in self._skills:
            raise ValueError(f"Skill not found: {name}")
        return self._skills[name]

    def has(self, name: str) -> bool:
        return name in self._skills

    # ── Progressive Disclosure ────────────────────────────────

    def list_skills(self) -> list[dict]:
        """L1 disclosure: lightweight index for fast scanning"""
        return [
            {
                "name": s.name,
                "description": s.description,
                "tags": s.tags,
                "version": s.version,
            }
            for s in self._skills.values()
        ]

    def get_manifest(self, name: str) -> dict:
        """L2 disclosure: full metadata including params and schema"""
        s = self.get(name)
        return {
            "name": s.name,
            "description": s.description,
            "version": s.version,
            "tags": s.tags,
            "required_tools": s.required_tools,
            "input_schema": s.input_schema,
            "output_schema": s.output_schema,
            "executor": s.executor,
        }

    def to_llm_prompt(self, name: str, level: str = "full") -> str:
        """Return skill description at given disclosure level"""
        s = self.get(name)
        if level == "index":
            return f"[{s.name}] {s.description}\nTags: {', '.join(s.tags)}"

        if level == "manifest":
            params = "\n".join(
                f"  - {p.get('name')} ({p.get('type')}): {p.get('description')}{' [required]' if p.get('required') else ''}"
                for p in s.input_schema
            )
            return f"""[{s.name}] {s.description}
Tags: {', '.join(s.tags)}
Parameters:
{params}"""

        # level == "full"
        return s.raw_markdown

    def list_for_llm(self, level: str = "index") -> str:
        """Generate complete skill list for LLM selection"""
        return "\n\n".join(
            self.to_llm_prompt(name, level=level)
            for name in sorted(self._skills)
        )

    # ── Matching ─────────────────────────────────────────────

    def match(self, task_description: str) -> list[tuple[str, float]]:
        """Match most relevant skill by task description using L1 data only"""
        task_lower = task_description.lower()
        scored = []
        for name, skill in self._skills.items():
            score = 0.0
            if skill.name.lower() in task_lower:
                score += 3.0
            desc_words = set(skill.description.lower().split())
            task_words = set(task_lower.split())
            overlap = len(desc_words & task_words)
            score += overlap * 0.5
            for tag in skill.tags:
                if tag.lower() in task_lower:
                    score += 1.0
            if score > 0:
                scored.append((name, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored

    def auto_select(self, task_description: str, top_k: int = 3) -> list[str]:
        """Auto-select most likely needed skills"""
        matches = self.match(task_description)
        return [name for name, _ in matches[:top_k]]

    # ── Execution ────────────────────────────────────────────

    async def execute(self, skill_name: str, kernel, **params) -> SkillResult:
        """Execute a skill by loading its executor function"""
        skill = self.get(skill_name)
        validated = self._validate_params(skill, params)

        if not skill.executor:
            return SkillResult(
                success=False,
                message=f"Skill '{skill_name}' has no executor defined",
            )

        try:
            module_path, func_name = skill.executor.rsplit(":", 1)
            module = importlib.import_module(module_path)
            func = getattr(module, func_name)
        except Exception as e:
            _logger.error("[SkillExecutor] Failed to load executor for %s: %s", skill_name, e)
            return SkillResult(
                success=False,
                message=f"Failed to load executor for {skill_name}: {e}",
            )

        try:
            return await func(kernel, context=self._context, **validated)
        except Exception as e:
            _logger.error("[SkillExecutor] %s execution failed: %s", skill_name, e)
            return SkillResult(success=False, message=str(e))

    @staticmethod
    def _validate_params(skill: SkillMD, params: dict) -> dict:
        """Validate params against input_schema and apply defaults"""
        validated = dict(params)
        for schema in skill.input_schema:
            name = schema.get("name")
            required = schema.get("required", True)
            default = schema.get("default")
            if name not in validated or validated[name] is None:
                if required and default is None:
                    raise ValueError(f"Missing required parameter: {name}")
                if default is not None:
                    validated[name] = default
        return validated
