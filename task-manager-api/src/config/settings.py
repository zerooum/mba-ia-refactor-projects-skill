"""Configuração da aplicação lida do ambiente (.env na raiz do projeto)."""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INSTANCE_PATH = str(PROJECT_ROOT / "instance")

load_dotenv(PROJECT_ROOT / ".env")


def require_env(name: str) -> str:
    """Lê uma variável obrigatória; falha com mensagem clara se ausente."""
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"variável de ambiente obrigatória ausente: {name} (veja .env.example)")
    return value


class Settings:
    def __init__(self):
        self.SECRET_KEY = require_env("SECRET_KEY")
        self.SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///tasks.db")
        self.SQLALCHEMY_TRACK_MODIFICATIONS = False
        self.DEBUG = os.getenv("DEBUG", "false").lower() == "true"
        self.HOST = os.getenv("HOST", "0.0.0.0")
        self.PORT = int(os.getenv("PORT", "5000"))
        self.CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
        self.TOKEN_MAX_AGE = int(os.getenv("TOKEN_MAX_AGE", "3600"))
