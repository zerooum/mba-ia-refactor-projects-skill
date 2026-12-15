import logging

from flask import Blueprint, current_app, jsonify

from middlewares.auth import require_admin, require_owner_or_admin
from views import serializers, validators

log = logging.getLogger(__name__)


def make_usuario_routes(controller):
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    @require_admin
    def listar_usuarios():
        return jsonify({"dados": [serializers.usuario(u) for u in controller.listar()], "sucesso": True}), 200

    @bp.get("/usuarios/<int:usuario_id>")
    @require_owner_or_admin("usuario_id")
    def buscar_usuario(usuario_id):
        return jsonify({"dados": serializers.usuario(controller.obter(usuario_id)), "sucesso": True}), 200

    @bp.post("/usuarios")
    def criar_usuario():
        nome, email, senha = validators.cadastro_usuario(validators.corpo_json())
        usuario_id = controller.cadastrar(nome, email, senha)
        log.info("Usuário criado: %s", email)
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    @bp.post("/login")
    def login():
        email, senha = validators.credenciais(validators.corpo_json())
        usuario = controller.autenticar(email, senha)
        if usuario is None:
            log.info("Login falhou: %s", email)
            return jsonify({"erro": "Email ou senha inválidos", "sucesso": False}), 401
        log.info("Login bem-sucedido: %s", email)
        return jsonify({
            "dados": serializers.usuario_sessao(usuario),
            "sucesso": True,
            "mensagem": "Login OK",
            "token": current_app.extensions["tokens"].emitir(usuario),
        }), 200

    return bp
