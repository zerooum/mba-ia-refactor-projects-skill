import logging

from flask import Blueprint, jsonify

from middlewares.auth import require_owner_or_admin, require_role
from models.constantes import TIPO_ADMIN
from views import serializers, validators

log = logging.getLogger(__name__)


def make_usuario_routes(controller, tokens) -> Blueprint:
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    @require_role(TIPO_ADMIN)
    def listar_usuarios():
        return jsonify({"dados": [serializers.usuario(u) for u in controller.listar()], "sucesso": True}), 200

    @bp.get("/usuarios/<int:id>")
    @require_owner_or_admin("id")
    def buscar_usuario(id):
        return jsonify({"dados": serializers.usuario(controller.obter(id)), "sucesso": True}), 200

    @bp.post("/usuarios")
    def criar_usuario():
        usuario_id = controller.criar(**validators.usuario_input())
        log.info("Usuário criado: id %s", usuario_id)
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    @bp.post("/login")
    def login():
        usuario = controller.autenticar(**validators.login_input())
        log.info("Login bem-sucedido: id %s", usuario.id)
        return jsonify({"dados": serializers.usuario_login(usuario), "sucesso": True,
                        "mensagem": "Login OK", "token": tokens.emitir(usuario)}), 200

    return bp
