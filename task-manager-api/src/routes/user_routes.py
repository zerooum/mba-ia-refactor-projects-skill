import logging

from flask import Blueprint, g, jsonify, request

from middlewares.auth import current_user_optional, require_owner_or_admin, require_role
from models.constants import ADMIN_ROLE
from routes import serializers
from routes.params import pagination

log = logging.getLogger(__name__)


def make_user_routes(user_service, auth_service, login_limiter):
    bp = Blueprint('users', __name__)

    @bp.route('/users', methods=['GET'])
    @require_role(ADMIN_ROLE)
    def get_users():
        users = user_service.list_users(pagination())
        return jsonify([serializers.user_list_item(u, n) for u, n in users]), 200

    @bp.route('/users/<int:user_id>', methods=['GET'])
    @require_owner_or_admin('user_id')
    def get_user(user_id):
        user = user_service.get_user(user_id)
        return jsonify(serializers.user_detail(user, user_service.user_tasks(user_id))), 200

    @bp.route('/users', methods=['POST'])
    def create_user():
        user = user_service.create_user(request.get_json(), actor=current_user_optional())
        log.info("Usuário criado: %s - %s", user.id, user.name)
        return jsonify(serializers.user_public(user)), 201

    @bp.route('/users/<int:user_id>', methods=['PUT'])
    @require_owner_or_admin('user_id')
    def update_user(user_id):
        user = user_service.update_user(user_id, request.get_json(), actor=g.current_user)
        return jsonify(serializers.user_public(user)), 200

    @bp.route('/users/<int:user_id>', methods=['DELETE'])
    @require_role(ADMIN_ROLE)
    def delete_user(user_id):
        user_service.delete_user(user_id)
        log.info("Usuário deletado: %s", user_id)
        return jsonify({'message': 'Usuário deletado com sucesso'}), 200

    @bp.route('/users/<int:user_id>/tasks', methods=['GET'])
    @require_owner_or_admin('user_id')
    def get_user_tasks(user_id):
        return jsonify([serializers.user_task_item(t) for t in user_service.user_tasks(user_id)]), 200

    @bp.route('/login', methods=['POST'])
    @login_limiter.protect
    def login():
        user = user_service.authenticate(request.get_json())
        return jsonify({
            'message': 'Login realizado com sucesso',
            'user': serializers.user_public(user),
            'token': auth_service.issue_token(user),
        }), 200

    return bp
