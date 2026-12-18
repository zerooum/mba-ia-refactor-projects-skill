"""Casos de uso de sistema: healthcheck e reset do banco."""
import logging

from models.constantes import VERSAO

logger = logging.getLogger(__name__)


class SistemaController:
    def __init__(self, sistema, ambiente: str, debug: bool):
        self.sistema = sistema
        self.ambiente = ambiente
        self.debug = debug

    def health(self) -> dict:
        return {
            "status": "ok",
            "database": "connected",
            "counts": self.sistema.contagens(),
            "versao": VERSAO,
            "ambiente": self.ambiente,
            "debug": self.debug,
        }

    def resetar(self) -> None:
        self.sistema.resetar()
        logger.warning("!!! BANCO DE DADOS RESETADO !!!")
