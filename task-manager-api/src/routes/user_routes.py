from flask import Blueprint, g, jsonify, request

from middlewares.auth import require_admin, require_owner_or_admin
from routes.serializers import task_to_dict, user_list_item, user_task_item, user_to_dict
from utils.helpers import utcnow


def make_user_routes(user_service, auth_service):
    bp = Blueprint('users', __name__)

    @bp.route('/users', methods=['GET'])
    @require_admin
    def get_users():
        return jsonify([user_list_item(u, n) for u, n in user_service.list_users_with_task_count()]), 200

    @bp.route('/users/<int:user_id>', methods=['GET'])
    @require_owner_or_admin('user_id')
    def get_user(user_id):
        data = user_to_dict(user_service.get_user(user_id))
        data['tasks'] = [task_to_dict(t) for t in user_service.get_user_tasks(user_id)]
        return jsonify(data), 200

    @bp.route('/users', methods=['POST'])
    @require_admin
    def create_user():
        user = user_service.create_user(request.get_json())
        return jsonify(user_to_dict(user)), 201

    @bp.route('/users/<int:user_id>', methods=['PUT'])
    @require_owner_or_admin('user_id')
    def update_user(user_id):
        user = user_service.update_user(user_id, request.get_json(), g.current_user)
        return jsonify(user_to_dict(user)), 200

    @bp.route('/users/<int:user_id>', methods=['DELETE'])
    @require_owner_or_admin('user_id')
    def delete_user(user_id):
        user_service.delete_user(user_id)
        return jsonify({'message': 'Usuário deletado com sucesso'}), 200

    @bp.route('/users/<int:user_id>/tasks', methods=['GET'])
    @require_owner_or_admin('user_id')
    def get_user_tasks(user_id):
        now = utcnow()
        return jsonify([user_task_item(t, now) for t in user_service.get_user_tasks(user_id)]), 200

    @bp.route('/login', methods=['POST'])
    def login():
        user = user_service.authenticate(request.get_json())
        return jsonify({
            'message': 'Login realizado com sucesso',
            'user': user_to_dict(user),
            'token': auth_service.issue_token(user),
        }), 200

    return bp
