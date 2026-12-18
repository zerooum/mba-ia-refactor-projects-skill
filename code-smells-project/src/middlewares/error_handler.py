"""Tratamento central de erros: exceção de domínio → status; inesperada → log + mensagem genérica."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from models.errors import DomainError

logger = logging.getLogger(__name__)


def register_error_handlers(app) -> None:
    @app.errorhandler(DomainError)
    def erro_de_dominio(e: DomainError):
        return jsonify({"erro": e.mensagem, "sucesso": False}), e.status

    @app.errorhandler(HTTPException)
    def erro_http(e: HTTPException):
        return jsonify({"erro": e.description, "sucesso": False}), e.code

    @app.errorhandler(Exception)
    def erro_inesperado(_e: Exception):
        logger.exception("erro não tratado")
        return jsonify({"erro": "Erro interno do servidor", "sucesso": False}), 500
