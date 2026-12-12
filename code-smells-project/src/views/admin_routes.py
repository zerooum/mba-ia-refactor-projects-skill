import logging

from flask import Blueprint, jsonify

from middlewares.auth import require_role
from models.constantes import TIPO_ADMIN

log = logging.getLogger(__name__)


def make_admin_routes(controller) -> Blueprint:
    bp = Blueprint("admin", __name__)

    @bp.post("/admin/reset-db")
    @require_role(TIPO_ADMIN)
    def reset_database():
        controller.resetar()
        log.warning("!!! BANCO DE DADOS RESETADO !!!")
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200

    # POST /admin/query removida (BC-2): executava SQL arbitrário vindo do corpo da requisição.

    return bp
