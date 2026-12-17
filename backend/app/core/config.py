from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "ZENO AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "zeno-dev-secret-key-change-in-production-32chars"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    DATABASE_URL: str = "sqlite:///./zeno_dev.db"
    STORAGE_DIR: str = "./storage"
    MAX_UPLOAD_MB: int = 50

    AI_PROVIDER: str = "offline"  # offline | ollama | gemini | groq | openai_compatible
    AI_FALLBACK_TO_OFFLINE: bool = True

    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434/v1"
    OLLAMA_MODEL: str = "gemma3:1b"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "text-embedding-004"

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_WHISPER_MODEL: str = "whisper-large-v3-turbo"

    OPENAI_COMPAT_BASE_URL: str = ""
    OPENAI_COMPAT_API_KEY: str = ""
    OPENAI_COMPAT_MODEL: str = ""

    STT_PROVIDER: str = "auto"
    LOCAL_WHISPER_MODEL: str = "tiny"
    SARVAM_API_KEY: str = ""

    TTS_PROVIDER: str = "auto"  # auto | google_cloud | edge_tts | client_only
    GOOGLE_TTS_API_KEY: str = ""
    GOOGLE_TTS_VOICE_EN: str = "en-IN-Chirp3-HD-Aoede"
    GOOGLE_TTS_VOICE_TA: str = "ta-IN-Chirp3-HD-Aoede"
    EDGE_TTS_VOICE_EN: str = "en-IN-NeerjaNeural"
    EDGE_TTS_VOICE_TA: str = "ta-IN-PallaviNeural"

    EMBEDDING_PROVIDER: str = "auto"  # auto | fastembed | offline
    FASTEMBED_MODEL: str = "BAAI/bge-small-en-v1.5"

    RATE_LIMIT_PER_MINUTE: int = 120

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def storage_path(self) -> Path:
        p = Path(self.STORAGE_DIR).resolve()
        p.mkdir(parents=True, exist_ok=True)
        for sub in ("uploads", "recordings", "generated"):
            (p / sub).mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
