"""Tradução central de exceções para JSON. Detalhe interno vai para o log, nunca para o cliente."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from models.errors import DomainError

log = logging.getLogger(__name__)


def register_error_handlers(app) -> None:
    @app.errorhandler(DomainError)
    def _dominio(e: DomainError):
        return jsonify({"erro": e.mensagem, "sucesso": False}), e.status

    @app.errorhandler(HTTPException)
    def _http(e: HTTPException):
        return jsonify({"erro": e.description, "sucesso": False}), e.code

    @app.errorhandler(Exception)
    def _inesperado(e: Exception):
        log.exception("erro não tratado")
        return jsonify({"erro": "Erro interno", "sucesso": False}), 500
