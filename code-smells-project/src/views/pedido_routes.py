"""Rotas de pedido: HTTP ↔ PedidoController."""
from flask import Blueprint, jsonify

from middlewares.auth import garantir_dono_ou_admin, require_admin, require_auth, require_owner_or_admin
from views.serializers import pedido_dict
from views.validators import corpo_json, validar_paginacao, validar_pedido, validar_status


def make_pedido_routes(controller) -> Blueprint:
    bp = Blueprint("pedidos", __name__)

    @bp.post("/pedidos")
    @require_auth
    def criar_pedido():
        usuario_id, itens = validar_pedido(corpo_json())
        garantir_dono_ou_admin(usuario_id)
        resultado = controller.criar(usuario_id, itens)
        return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201

    @bp.get("/pedidos")
    @require_admin
    def listar_todos_pedidos():
        return jsonify({"dados": [pedido_dict(p) for p in controller.listar(None, *validar_paginacao())], "sucesso": True}), 200

    @bp.get("/pedidos/usuario/<int:usuario_id>")
    @require_owner_or_admin("usuario_id")
    def listar_pedidos_usuario(usuario_id):
        return jsonify({"dados": [pedido_dict(p) for p in controller.listar(usuario_id)], "sucesso": True}), 200

    @bp.put("/pedidos/<int:pedido_id>/status")
    @require_admin
    def atualizar_status_pedido(pedido_id):
        controller.atualizar_status(pedido_id, validar_status())
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200

    return bp
