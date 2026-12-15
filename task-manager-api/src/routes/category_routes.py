from flask import Blueprint, jsonify, request

from middlewares.auth import require_admin, require_auth
from routes.serializers import category_to_dict, category_with_count


def make_category_routes(category_service):
    bp = Blueprint('categories', __name__)

    @bp.route('/categories', methods=['GET'])
    @require_auth
    def get_categories():
        return jsonify([category_with_count(c, n) for c, n in category_service.list_with_task_count()]), 200

    @bp.route('/categories', methods=['POST'])
    @require_admin
    def create_category():
        return jsonify(category_to_dict(category_service.create_category(request.get_json()))), 201

    @bp.route('/categories/<int:cat_id>', methods=['PUT'])
    @require_admin
    def update_category(cat_id):
        return jsonify(category_to_dict(category_service.update_category(cat_id, request.get_json()))), 200

    @bp.route('/categories/<int:cat_id>', methods=['DELETE'])
    @require_admin
    def delete_category(cat_id):
        category_service.delete_category(cat_id)
        return jsonify({'message': 'Categoria deletada'}), 200

    return bp
