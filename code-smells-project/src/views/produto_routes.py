import logging

from flask import Blueprint, jsonify, request

from middlewares.auth import require_admin
from views import serializers, validators

log = logging.getLogger(__name__)


def make_produto_routes(controller):
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar_produtos():
        produtos = [serializers.produto(p) for p in controller.listar()]
        log.info("Listando %d produtos", len(produtos))
        return jsonify({"dados": produtos, "sucesso": True}), 200

    @bp.get("/produtos/busca")
    def buscar_produtos():
        resultados = controller.buscar(
            request.args.get("q", ""),
            request.args.get("categoria", None),
            validators.preco_query("preco_min"),
            validators.preco_query("preco_max"),
        )
        dados = [serializers.produto(p) for p in resultados]
        return jsonify({"dados": dados, "total": len(dados), "sucesso": True}), 200

    @bp.get("/produtos/<int:produto_id>")
    def buscar_produto(produto_id):
        return jsonify({"dados": serializers.produto(controller.obter(produto_id)), "sucesso": True}), 200

    @bp.post("/produtos")
    @require_admin
    def criar_produto():
        produto_id = controller.criar(*validators.produto(validators.corpo_json()))
        log.info("Produto criado com ID: %s", produto_id)
        return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201

    @bp.put("/produtos/<int:produto_id>")
    @require_admin
    def atualizar_produto(produto_id):
        dados = validators.corpo_json()
        controller.obter(produto_id)
        controller.atualizar(produto_id, *validators.produto(dados))
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

    @bp.delete("/produtos/<int:produto_id>")
    @require_admin
    def deletar_produto(produto_id):
        controller.remover(produto_id)
        log.info("Produto %s deletado", produto_id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200

    return bp
