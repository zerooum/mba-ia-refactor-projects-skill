"""Configuração da aplicação, lida do ambiente (e de `.env` na raiz do projeto)."""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def _obrigatoria(nome):
    valor = os.getenv(nome)
    if not valor:
        raise RuntimeError(f"variável de ambiente obrigatória ausente: {nome} (veja .env.example)")
    return valor


def _bool(nome, padrao="false"):
    return os.getenv(nome, padrao).strip().lower() in ("1", "true", "yes", "on")


def _lista(nome):
    return [item.strip() for item in os.getenv(nome, "").split(",") if item.strip()]


def _caminho(nome, padrao):
    caminho = Path(os.getenv(nome, padrao))
    return str(caminho if caminho.is_absolute() else PROJECT_ROOT / caminho)


class Settings:
    def __init__(self):
        self.SECRET_KEY = _obrigatoria("SECRET_KEY")
        self.ADMIN_SEED_PASSWORD = _obrigatoria("ADMIN_SEED_PASSWORD")
        self.DEBUG = _bool("DEBUG")
        self.HOST = os.getenv("HOST", "127.0.0.1")
        self.PORT = int(os.getenv("PORT", "5000"))
        self.DB_PATH = _caminho("DB_PATH", "loja.db")
        self.CORS_ORIGINS = _lista("CORS_ORIGINS")
        self.TOKEN_MAX_AGE = int(os.getenv("TOKEN_MAX_AGE", "3600"))
        self.AMBIENTE = os.getenv("AMBIENTE", "producao")
