from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv as load_env


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    database_path: Path
    workspace_root: Path
    codex_timeout_seconds: int = 900
    max_html_bytes: int = 10 * 1024 * 1024
    retention_hours: int = 24
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = ""
    max_image_bytes: int = 10 * 1024 * 1024
    allowed_user_ids: frozenset[int] = frozenset()
    codex_model: str = ""
    codex_thinking_level: str = ""

    @classmethod
    def from_env(cls) -> "Settings":
        load_env(".env")
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        if not token:
            raise RuntimeError("TELEGRAM_BOT_TOKEN is required")
        return cls(
            telegram_bot_token=token,
            database_path=Path(os.environ.get("DATABASE_PATH", "data/ai_tutor.sqlite3")),
            workspace_root=Path(os.environ.get("WORKSPACE_ROOT", "data/jobs")),
            codex_timeout_seconds=int(os.environ.get("CODEX_TIMEOUT_SECONDS", "900")),
            codex_model=os.environ.get("CODEX_MODEL", "").strip(),
            codex_thinking_level=os.environ.get("CODEX_THINKING_LEVEL", "").strip(),
            max_html_bytes=int(os.environ.get("MAX_HTML_BYTES", str(10 * 1024 * 1024))),
            retention_hours=int(os.environ.get("RETENTION_HOURS", "24")),
            llm_api_key=os.environ.get("LLM_API_KEY", "").strip(),
            llm_base_url=os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").strip(),
            llm_model=os.environ.get("LLM_MODEL", "").strip(),
            max_image_bytes=int(os.environ.get("MAX_IMAGE_BYTES", str(10 * 1024 * 1024))),
            allowed_user_ids=frozenset(
                int(value.strip())
                for value in os.environ.get("ALLOWED_USER_IDS", "").strip().strip("[]").split(",")
                if value.strip()
            ),
        )
