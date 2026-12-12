"""Configuração da aplicação, lida do ambiente (.env na raiz do projeto)."""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def _obrigatoria(nome: str) -> str:
    valor = os.getenv(nome)
    if not valor:
        raise RuntimeError(
            f"Variável de ambiente {nome} não definida. Copie .env.example para .env e preencha."
        )
    return valor


def _caminho(valor: str) -> str:
    caminho = Path(valor)
    return str(caminho if caminho.is_absolute() else PROJECT_ROOT / caminho)


class Settings:
    def __init__(self):
        self.SECRET_KEY = _obrigatoria("SECRET_KEY")
        self.DEBUG = os.getenv("DEBUG", "false").lower() == "true"
        self.HOST = os.getenv("HOST", "0.0.0.0")
        self.PORT = int(os.getenv("PORT", "5000"))
        self.DB_PATH = _caminho(os.getenv("DB_PATH", "loja.db"))
        self.CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
        self.TOKEN_MAX_AGE = int(os.getenv("TOKEN_MAX_AGE", "28800"))
        # senhas do seed: só exigidas quando o banco é criado vazio
        self.ADMIN_SEED_PASSWORD = os.getenv("ADMIN_SEED_PASSWORD")
        self.CLIENTE_SEED_PASSWORD = os.getenv("CLIENTE_SEED_PASSWORD")
