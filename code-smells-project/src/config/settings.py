"""Configuração da aplicação, lida do ambiente (e do `.env` na raiz do projeto)."""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


class ConfigError(RuntimeError):
    """Configuração obrigatória ausente ou inválida."""


def _caminho_do_projeto(valor: str) -> str:
    caminho = Path(valor)
    return str(caminho if caminho.is_absolute() else PROJECT_ROOT / caminho)


def _lista(valor: str) -> list[str]:
    return [item.strip() for item in valor.split(",") if item.strip()]


class Settings:
    def __init__(self):
        self.SECRET_KEY = os.environ.get("SECRET_KEY")
        if not self.SECRET_KEY:
            raise ConfigError("SECRET_KEY não definida: copie .env.example para .env e defina um valor")
        self.DEBUG = os.getenv("DEBUG", "false").strip().lower() == "true"
        self.HOST = os.getenv("HOST", "127.0.0.1")
        self.PORT = int(os.getenv("PORT", "5000"))
        self.DB_PATH = _caminho_do_projeto(os.getenv("DB_PATH", "loja.db"))
        self.AMBIENTE = os.getenv("AMBIENTE", "producao")
        self.SEED_ADMIN_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD", "")
        self.SEED_CLIENT_PASSWORD = os.getenv("SEED_CLIENT_PASSWORD", "")
        self.TOKEN_MAX_AGE = int(os.getenv("TOKEN_MAX_AGE", "3600"))
        self.CORS_ORIGINS = _lista(os.getenv("CORS_ORIGINS", ""))
        self.LOGIN_RATE_LIMIT = os.getenv("LOGIN_RATE_LIMIT", "10 per minute")
