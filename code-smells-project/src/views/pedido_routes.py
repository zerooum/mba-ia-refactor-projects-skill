from flask import Blueprint, jsonify

from middlewares.auth import require_owner_or_admin, require_role
from models.constantes import TIPO_ADMIN
from views import serializers, validators


def make_pedido_routes(controller) -> Blueprint:
    bp = Blueprint("pedidos", __name__)

    @bp.post("/pedidos")
    @require_owner_or_admin("usuario_id", origem="body")
    def criar_pedido():
        resultado = controller.criar(**validators.pedido_input())
        return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201

    @bp.get("/pedidos")
    @require_role(TIPO_ADMIN)
    def listar_todos_pedidos():
        return jsonify({"dados": [serializers.pedido(p) for p in controller.listar()], "sucesso": True}), 200

    @bp.get("/pedidos/usuario/<int:usuario_id>")
    @require_owner_or_admin("usuario_id")
    def listar_pedidos_usuario(usuario_id):
        pedidos = controller.listar(usuario_id)
        return jsonify({"dados": [serializers.pedido(p) for p in pedidos], "sucesso": True}), 200

    @bp.put("/pedidos/<int:pedido_id>/status")
    @require_role(TIPO_ADMIN)
    def atualizar_status_pedido(pedido_id):
        controller.atualizar_status(pedido_id, validators.status_input())
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200

    return bp
