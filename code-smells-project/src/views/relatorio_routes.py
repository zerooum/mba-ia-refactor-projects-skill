from flask import Blueprint, jsonify

from middlewares.auth import require_role
from models.constantes import TIPO_ADMIN


def make_relatorio_routes(controller) -> Blueprint:
    bp = Blueprint("relatorios", __name__)

    @bp.get("/relatorios/vendas")
    @require_role(TIPO_ADMIN)
    def relatorio_vendas():
        return jsonify({"dados": controller.vendas(), "sucesso": True}), 200

    return bp
