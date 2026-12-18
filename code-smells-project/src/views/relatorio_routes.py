"""Rotas de relatório: HTTP ↔ RelatorioController."""
from flask import Blueprint, jsonify

from middlewares.auth import require_admin


def make_relatorio_routes(controller) -> Blueprint:
    bp = Blueprint("relatorios", __name__)

    @bp.get("/relatorios/vendas")
    @require_admin
    def relatorio_vendas():
        return jsonify({"dados": controller.vendas(), "sucesso": True}), 200

    return bp
