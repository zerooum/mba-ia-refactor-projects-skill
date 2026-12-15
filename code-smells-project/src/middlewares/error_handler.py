import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from models.errors import DomainError

log = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(DomainError)
    def _dominio(e):
        return jsonify({"erro": str(e), "sucesso": False}), e.status

    @app.errorhandler(HTTPException)
    def _http(e):
        return jsonify({"erro": e.description, "sucesso": False}), e.code

    @app.errorhandler(Exception)
    def _inesperado(e):
        log.exception("erro não tratado")
        return jsonify({"erro": "Erro interno do servidor", "sucesso": False}), 500
