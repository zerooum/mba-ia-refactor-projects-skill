"""Rotas de sistema: índice, healthcheck e administração."""
from flask import Blueprint, jsonify

from middlewares.auth import require_admin
from models.constantes import VERSAO

_ENDPOINTS = {
    "produtos": "/produtos",
    "usuarios": "/usuarios",
    "pedidos": "/pedidos",
    "login": "/login",
    "relatorios": "/relatorios/vendas",
    "health": "/health",
}


def make_sistema_routes(controller) -> Blueprint:
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
    def index():
        return jsonify({"mensagem": "Bem-vindo à API da Loja", "versao": VERSAO, "endpoints": _ENDPOINTS})

    @bp.get("/health")
    def health_check():
        return jsonify(controller.health()), 200

    @bp.post("/admin/reset-db")
    @require_admin
    def reset_database():
        controller.resetar()
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200

    return bp
