from flask import Blueprint, jsonify, request

from middlewares.auth import require_auth, require_role
from models.constants import ADMIN_ROLE
from routes import serializers


def make_category_routes(category_service):
    bp = Blueprint('categories', __name__)

    @bp.route('/categories', methods=['GET'])
    @require_auth
    def get_categories():
        return jsonify([serializers.category_with_count(c, n) for c, n in category_service.list_with_counts()]), 200

    @bp.route('/categories', methods=['POST'])
    @require_role(ADMIN_ROLE)
    def create_category():
        return jsonify(category_service.create_category(request.get_json()).to_dict()), 201

    @bp.route('/categories/<int:cat_id>', methods=['PUT'])
    @require_role(ADMIN_ROLE)
    def update_category(cat_id):
        return jsonify(category_service.update_category(cat_id, request.get_json()).to_dict()), 200

    @bp.route('/categories/<int:cat_id>', methods=['DELETE'])
    @require_role(ADMIN_ROLE)
    def delete_category(cat_id):
        category_service.delete_category(cat_id)
        return jsonify({'message': 'Categoria deletada'}), 200

    return bp
