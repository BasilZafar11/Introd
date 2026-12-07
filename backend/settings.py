import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    database_url: str
    jwt_secret: str
    jwt_issuer: str
    jwt_audience: str
    origins: tuple[str, ...]
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"

    @classmethod
    def from_env(cls):
        load_dotenv(ROOT / ".env")
        database_url = os.environ.get("DATABASE_URL", "")
        jwt_secret = os.environ.get("JWT_SECRET", "")
        if not database_url or len(jwt_secret.encode()) < 32:
            raise RuntimeError("Set DATABASE_URL and a randomly generated JWT_SECRET of at least 32 bytes.")
        origins = tuple(dict.fromkeys(
            origin.strip().rstrip("/") for origin in os.environ.get(
                "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
            ).split(",") if origin.strip()
        ))
        if any(not origin.startswith(("http://", "https://")) or "*" in origin for origin in origins):
            raise RuntimeError("CORS_ORIGINS requires explicit HTTP origins.")
        return cls(database_url, jwt_secret, os.environ.get("JWT_ISSUER", "introd-api"),
                   os.environ.get("JWT_AUDIENCE", "introd-web"), origins, os.environ.get("GROQ_API_KEY", ""),
                   os.environ.get("GROQ_MODEL") or "openai/gpt-oss-20b")
