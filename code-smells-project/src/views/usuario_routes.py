"""Rotas de usuário e login: HTTP ↔ UsuarioController."""
from flask import Blueprint, jsonify

from middlewares.auth import require_admin, require_owner_or_admin
from views.serializers import usuario_login, usuario_publico
from views.validators import corpo_json, validar_cadastro, validar_login, validar_paginacao


def make_usuario_routes(controller, tokens, limitar_login) -> Blueprint:
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    @require_admin
    def listar_usuarios():
        return jsonify({"dados": [usuario_publico(u) for u in controller.listar(*validar_paginacao())], "sucesso": True}), 200

    @bp.get("/usuarios/<int:usuario_id>")
    @require_owner_or_admin("usuario_id")
    def buscar_usuario(usuario_id):
        return jsonify({"dados": usuario_publico(controller.obter(usuario_id)), "sucesso": True}), 200

    @bp.post("/usuarios")
    def criar_usuario():
        usuario_id = controller.criar(*validar_cadastro(corpo_json()))
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    @bp.post("/login")
    @limitar_login
    def login():
        usuario = controller.autenticar(*validar_login())
        return jsonify({
            "dados": usuario_login(usuario), "sucesso": True, "mensagem": "Login OK", "token": tokens.emitir(usuario),
        }), 200

    return bp
