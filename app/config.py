import os
from pathlib import Path
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent

def _load_env_file(filepath: Path) -> dict:
    values = {}
    if filepath.is_file():
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, val = line.split("=", 1)
                    values[key.strip()] = val.strip()
        except Exception:
            pass
    return values

_env_values = _load_env_file(BASE_DIR / ".env")

class Settings(BaseModel):
    ollama_base_url: str = Field(default_factory=lambda: os.getenv("OLLAMA_BASE_URL", _env_values.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")))
    ollama_model: str = Field(default_factory=lambda: os.getenv("OLLAMA_MODEL", _env_values.get("OLLAMA_MODEL", "qwen2.5:7b")))
    ollama_num_ctx: int = Field(default_factory=lambda: int(os.getenv("OLLAMA_NUM_CTX", _env_values.get("OLLAMA_NUM_CTX", "4096"))))
    ollama_keep_alive: str = Field(default_factory=lambda: os.getenv("OLLAMA_KEEP_ALIVE", _env_values.get("OLLAMA_KEEP_ALIVE", "10m")))
    database_path: str = Field(default_factory=lambda: os.getenv("DATABASE_PATH", _env_values.get("DATABASE_PATH", "data/zeno.db")))
    max_upload_mb: int = Field(default_factory=lambda: int(os.getenv("MAX_UPLOAD_MB", _env_values.get("MAX_UPLOAD_MB", "8"))))
    max_tool_calls: int = Field(default_factory=lambda: int(os.getenv("MAX_TOOL_CALLS", _env_values.get("MAX_TOOL_CALLS", "3"))))
    max_agent_steps: int = Field(default_factory=lambda: int(os.getenv("MAX_AGENT_STEPS", _env_values.get("MAX_AGENT_STEPS", "5"))))
    enable_encyclopedia: bool = Field(default_factory=lambda: os.getenv("ENABLE_ENCYCLOPEDIA", _env_values.get("ENABLE_ENCYCLOPEDIA", "false")).lower() in ("true", "1", "yes"))
    model_timeout_seconds: float = Field(default_factory=lambda: float(os.getenv("MODEL_TIMEOUT_SECONDS", _env_values.get("MODEL_TIMEOUT_SECONDS", "120"))))
    max_history_messages: int = Field(default_factory=lambda: int(os.getenv("MAX_HISTORY_MESSAGES", _env_values.get("MAX_HISTORY_MESSAGES", "10"))))
    max_model_concurrency: int = Field(default_factory=lambda: int(os.getenv("MAX_MODEL_CONCURRENCY", _env_values.get("MAX_MODEL_CONCURRENCY", "1"))))

    @property
    def resolved_database_path(self) -> Path:
        p = Path(self.database_path)
        if not p.is_absolute():
            return BASE_DIR / p
        return p

settings = Settings()
