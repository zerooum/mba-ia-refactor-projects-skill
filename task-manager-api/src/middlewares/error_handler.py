import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from infra.database import db
from models.errors import DomainError

log = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(DomainError)
    def handle_domain_error(e):
        db.session.rollback()
        return jsonify({'error': e.message}), e.status

    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return jsonify({'error': e.description}), e.code

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        db.session.rollback()
        log.exception('erro não tratado')
        return jsonify({'error': 'Erro interno'}), 500
