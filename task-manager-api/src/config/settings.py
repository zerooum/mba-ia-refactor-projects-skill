"""Configuração da aplicação, lida do ambiente (.env na raiz do projeto)."""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def _env_bool(name, default="false"):
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes")


def _required(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"variável de ambiente {name} não definida: copie .env.example para .env e preencha")
    return value


class Settings:
    def __init__(self):
        self.SECRET_KEY = _required("SECRET_KEY")
        self.INSTANCE_PATH = str(PROJECT_ROOT / "instance")
        self.SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///tasks.db")
        self.SQLALCHEMY_TRACK_MODIFICATIONS = False
        self.DEBUG = _env_bool("FLASK_DEBUG")
        self.HOST = os.getenv("HOST", "0.0.0.0")
        self.PORT = int(os.getenv("PORT", "5000"))
        self.CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
        self.TOKEN_MAX_AGE = int(os.getenv("TOKEN_MAX_AGE", "3600"))
        self.LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))
        self.LOGIN_WINDOW_SECONDS = int(os.getenv("LOGIN_WINDOW_SECONDS", "300"))


def seed_password(name):
    """Senha de usuário do seed, sempre vinda do ambiente."""
    return _required(name)
