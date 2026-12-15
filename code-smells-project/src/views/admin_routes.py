import logging

from flask import Blueprint, jsonify

from middlewares.auth import require_admin

log = logging.getLogger(__name__)


def make_admin_routes(controller):
    bp = Blueprint("admin", __name__)

    @bp.post("/admin/reset-db")
    @require_admin
    def reset_database():
        controller.resetar_banco()
        log.warning("!!! BANCO DE DADOS RESETADO !!!")
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200

    return bp
