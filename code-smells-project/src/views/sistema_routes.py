from flask import Blueprint, jsonify

from models.constantes import VERSAO_API

AMBIENTE = "producao"


def make_sistema_routes(controller) -> Blueprint:
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
    def index():
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": VERSAO_API,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        })

    @bp.get("/health")
    def health_check():
        return jsonify({
            "status": "ok",
            "database": "connected",
            "counts": controller.contagens(),
            "versao": VERSAO_API,
            "ambiente": AMBIENTE,
        }), 200

    return bp
