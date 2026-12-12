import logging

from flask import Blueprint, jsonify

from middlewares.auth import require_role
from models.constantes import TIPO_ADMIN
from views import serializers, validators

log = logging.getLogger(__name__)


def make_produto_routes(controller) -> Blueprint:
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar_produtos():
        produtos = controller.listar()
        log.info("Listando %s produtos", len(produtos))
        return jsonify({"dados": [serializers.produto(p) for p in produtos], "sucesso": True}), 200

    @bp.get("/produtos/busca")
    def buscar_produtos():
        resultados = [serializers.produto(p) for p in controller.buscar(**validators.busca_input())]
        return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200

    @bp.get("/produtos/<int:id>")
    def buscar_produto(id):
        return jsonify({"dados": serializers.produto(controller.obter(id)), "sucesso": True}), 200

    @bp.post("/produtos")
    @require_role(TIPO_ADMIN)
    def criar_produto():
        produto_id = controller.criar(**validators.produto_input())
        log.info("Produto criado com ID: %s", produto_id)
        return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201

    @bp.put("/produtos/<int:id>")
    @require_role(TIPO_ADMIN)
    def atualizar_produto(id):
        controller.obter(id)  # 404 antes de validar o corpo, como no contrato original
        controller.atualizar(id, **validators.produto_input())
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

    @bp.delete("/produtos/<int:id>")
    @require_role(TIPO_ADMIN)
    def deletar_produto(id):
        controller.remover(id)
        log.info("Produto %s deletado", id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200

    return bp
