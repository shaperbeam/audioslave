import os
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "GIGGUARD 2.0"
    VERSION: str = "2.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Security & JWT
    SECRET_KEY: str = "gigguard-super-secret-jwt-key-for-development-change-in-production-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Database (Default to aiosqlite for zero-setup local dev/test, PostgreSQL in prod)
    DATABASE_URL: str = "sqlite+aiosqlite:///./gigguard.db"
    
    # DetectifAI Integration
    DETECTIF_BASE_URL: str = "https://platform.detectif.ai/v1"
    DETECTIF_API_KEY: str = "test_detectif_api_key"
    EIDOS_API_KEY: Optional[str] = None
    ALETHEIA_API_KEY: Optional[str] = None
    MOCK_DETECTIFAI: bool = True  # Automatically falls back to mock if True or if key is invalid
    
    # Biometric Thresholds
    EIDOS_SIMILARITY_THRESHOLD: float = 0.68  # Raised from 0.53 to 0.68 for strict, highly accurate speaker matching
    
    # CORS
    CORS_ORIGINS: List[str] = ["*"]
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
