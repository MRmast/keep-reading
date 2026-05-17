"""手动配置管理"""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMConfig:
    """单个 LLM 配置"""
    provider: str
    model: str
    api_key: str
    base_url: str = ""


@dataclass(frozen=True)
class Config:
    app_name: str = "Keep Reading Agent"
    app_version: str = "0.1.0"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    database_url: str = "sqlite:///data/keep_reading.db"
    max_workers: int = 4
    task_timeout: int = 3600
    paper_storage_dir: str = "papers"
    agent_storage_dir: str = "data/agents"

    # LLM 配置：主配置 + 最多 2 个备用
    llm: LLMConfig = LLMConfig(provider="openai", model="gpt-4o-mini", api_key="")
    llm_fallbacks: tuple[LLMConfig, ...] = ()

    # 双模型路由：Flash（快速/低成本）vs Deep（深度思考/高质量）
    llm_flash: LLMConfig = LLMConfig(provider="openai", model="gpt-4o-mini", api_key="")
    llm_deep: LLMConfig = LLMConfig(provider="openai", model="gpt-4o", api_key="")

    @classmethod
    def from_env(cls, env_file: str = ".env"):
        values = cls._load_env_file(env_file)
        values.update(dict(os.environ))

        llm = LLMConfig(
            provider=values.get("LLM_PROVIDER", "openai"),
            model=values.get("LLM_MODEL", "gpt-4o-mini"),
            api_key=values.get("LLM_API_KEY", ""),
            base_url=values.get("LLM_BASE_URL", ""),
        )

        fallbacks = []
        for i in range(1, 3):
            prefix = f"LLM_BACKUP{i}_"
            provider = values.get(f"{prefix}PROVIDER", "").strip()
            if not provider:
                continue
            fallbacks.append(
                LLMConfig(
                    provider=provider,
                    model=values.get(f"{prefix}MODEL", ""),
                    api_key=values.get(f"{prefix}API_KEY", ""),
                    base_url=values.get(f"{prefix}BASE_URL", ""),
                )
            )

        def _load_role(prefix: str, default: LLMConfig) -> LLMConfig:
            provider = values.get(f"{prefix}_PROVIDER", "").strip()
            if not provider:
                return default
            return LLMConfig(
                provider=provider,
                model=values.get(f"{prefix}_MODEL", default.model),
                api_key=values.get(f"{prefix}_API_KEY", default.api_key),
                base_url=values.get(f"{prefix}_BASE_URL", default.base_url),
            )

        llm_flash = _load_role("LLM_FLASH", llm)
        llm_deep = _load_role("LLM_DEEP", llm)

        return cls(
            app_name=values.get("APP_NAME", cls.app_name),
            app_version=values.get("APP_VERSION", cls.app_version),
            debug=cls._parse_bool(values.get("DEBUG", "false")),
            host=values.get("HOST", cls.host),
            port=cls._parse_int(values.get("PORT", str(cls.port))),
            database_url=values.get("DATABASE_URL", cls.database_url),
            max_workers=cls._parse_int(values.get("MAX_WORKERS", str(cls.max_workers))),
            task_timeout=cls._parse_int(values.get("TASK_TIMEOUT", str(cls.task_timeout))),
            paper_storage_dir=values.get("PAPER_STORAGE_DIR", cls.paper_storage_dir),
            agent_storage_dir=values.get("AGENT_STORAGE_DIR", cls.agent_storage_dir),
            llm=llm,
            llm_fallbacks=tuple(fallbacks),
            llm_flash=llm_flash,
            llm_deep=llm_deep,
        )

    @staticmethod
    def _load_env_file(path: str):
        values = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, value = line.split("=", 1)
                        values[key.strip()] = value.strip().strip('"').strip("'")
        return values

    @staticmethod
    def _parse_bool(value: str):
        return value.lower() in ("true", "1", "yes", "on")

    @staticmethod
    def _parse_int(value: str):
        return int(value)
