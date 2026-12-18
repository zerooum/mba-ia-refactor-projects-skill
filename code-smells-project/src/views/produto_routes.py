"""Rotas de produto: HTTP ↔ ProdutoController. Leitura pública, escrita só admin."""
from flask import Blueprint, jsonify

from middlewares.auth import require_admin
from views.serializers import produto_dict
from views.validators import corpo_json, validar_busca, validar_paginacao, validar_produto


def make_produto_routes(controller) -> Blueprint:
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar_produtos():
        return jsonify({"dados": [produto_dict(p) for p in controller.listar(*validar_paginacao())], "sucesso": True}), 200

    @bp.get("/produtos/busca")
    def buscar_produtos():
        resultados = [produto_dict(p) for p in controller.buscar(*validar_busca())]
        return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200

    @bp.get("/produtos/<int:produto_id>")
    def buscar_produto(produto_id):
        return jsonify({"dados": produto_dict(controller.obter(produto_id)), "sucesso": True}), 200

    @bp.post("/produtos")
    @require_admin
    def criar_produto():
        produto_id = controller.criar(*validar_produto(corpo_json()))
        return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201

    @bp.put("/produtos/<int:produto_id>")
    @require_admin
    def atualizar_produto(produto_id):
        controller.obter(produto_id)
        controller.atualizar(produto_id, *validar_produto(corpo_json()))
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

    @bp.delete("/produtos/<int:produto_id>")
    @require_admin
    def deletar_produto(produto_id):
        controller.remover(produto_id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200

    return bp
