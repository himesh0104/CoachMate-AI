from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    PROJECT_NAME: str = "CoachMate AI"
    DATABASE_URL: str
    DIRECT_URL: Optional[str] = None
    REDIS_URL: Optional[str] = None
    STOCKFISH_PATH: str
    STOCKFISH_POOL_SIZE: int = 2
    AUTH_SECRET: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    FRONTEND_URL: str = "http://localhost:3000"

    # Multi-provider AI Coach configuration (auto-falls back to deterministic if unset)
    AI_PROVIDER: Optional[str] = None
    AI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    AI_MODEL: Optional[str] = None
    OLLAMA_BASE_URL: Optional[str] = None

    # Optional Supabase REST / Auth metadata
    SUPABASE_URL: Optional[str] = None
    SUPABASE_PUBLISHABLE_KEY: Optional[str] = None
    SUPABASE_SECRET_KEY: Optional[str] = None
    SUPABASE_JWKS_URL: Optional[str] = None

    # Optional ONNX / YOLOv8 local chess vision model weights
    CHESS_VISION_MODEL_PATH: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
