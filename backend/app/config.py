"""
Application configuration, loaded from environment variables.

All secrets and environment-specific values must come from the environment
(or a local .env file during development) - never hard-coded here.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    MONGODB_URL: str = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    DATABASE_NAME: str = os.getenv("DATABASE_NAME", "career_predictor")
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "change_this_secret_for_skillbridge_jwt_auth_key")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

    # LLM Settings (Ollama / Gemini / Fallback)
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    # Job API Settings (Adzuna)
    ADZUNA_APP_ID: str = os.getenv("ADZUNA_APP_ID", "")
    ADZUNA_APP_KEY: str = os.getenv("ADZUNA_APP_KEY", "")
    ADZUNA_COUNTRY: str = os.getenv("ADZUNA_COUNTRY", "in")  # 'in' for India, 'us', 'gb', etc.
    JOB_CACHE_TTL_HOURS: int = int(os.getenv("JOB_CACHE_TTL_HOURS", "12"))


settings = Settings()
