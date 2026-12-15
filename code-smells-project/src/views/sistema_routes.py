from flask import Blueprint, jsonify

from models.constantes import VERSAO_API


def make_sistema_routes(controller):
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
        saude = controller.saude()
        if not saude["ok"]:
            return jsonify({"status": "erro", "detalhes": "banco indisponível"}), 500
        return jsonify({
            "status": "ok",
            "database": "connected",
            "counts": saude["counts"],
            "versao": saude["versao"],
            "ambiente": saude["ambiente"],
        }), 200

    return bp
