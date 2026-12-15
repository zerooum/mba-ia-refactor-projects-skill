from flask import Blueprint, g, jsonify

from middlewares.auth import require_admin, require_auth, require_owner_or_admin
from views import serializers, validators


def make_pedido_routes(controller):
    bp = Blueprint("pedidos", __name__)

    @bp.post("/pedidos")
    @require_auth
    def criar_pedido():
        usuario_id, itens = validators.pedido(validators.corpo_json())
        resultado = controller.criar(g.usuario, usuario_id, itens)
        return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201

    @bp.get("/pedidos")
    @require_admin
    def listar_todos_pedidos():
        return jsonify({"dados": [serializers.pedido(p) for p in controller.listar()], "sucesso": True}), 200

    @bp.get("/pedidos/usuario/<int:usuario_id>")
    @require_owner_or_admin("usuario_id")
    def listar_pedidos_usuario(usuario_id):
        pedidos = [serializers.pedido(p) for p in controller.listar_do_usuario(usuario_id)]
        return jsonify({"dados": pedidos, "sucesso": True}), 200

    @bp.put("/pedidos/<int:pedido_id>/status")
    @require_admin
    def atualizar_status_pedido(pedido_id):
        controller.atualizar_status(pedido_id, validators.status_pedido(validators.corpo_json()))
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200

    return bp
