from flask import Blueprint, g, jsonify, request

from middlewares.auth import require_auth
from routes.serializers import task_list_item, task_to_dict, task_with_overdue
from utils.helpers import utcnow


def make_task_routes(task_service):
    bp = Blueprint('tasks', __name__)

    @bp.route('/tasks', methods=['GET'])
    @require_auth
    def get_tasks():
        now = utcnow()
        return jsonify([task_list_item(t, now) for t in task_service.list_tasks()]), 200

    @bp.route('/tasks/<int:task_id>', methods=['GET'])
    @require_auth
    def get_task(task_id):
        return jsonify(task_with_overdue(task_service.get_task(task_id))), 200

    @bp.route('/tasks', methods=['POST'])
    @require_auth
    def create_task():
        task = task_service.create_task(request.get_json())
        return jsonify(task_to_dict(task)), 201

    @bp.route('/tasks/<int:task_id>', methods=['PUT'])
    @require_auth
    def update_task(task_id):
        task = task_service.update_task(task_id, request.get_json(), g.current_user)
        return jsonify(task_to_dict(task)), 200

    @bp.route('/tasks/<int:task_id>', methods=['DELETE'])
    @require_auth
    def delete_task(task_id):
        task_service.delete_task(task_id, g.current_user)
        return jsonify({'message': 'Task deletada com sucesso'}), 200

    @bp.route('/tasks/search', methods=['GET'])
    @require_auth
    def search_tasks():
        args = request.args
        tasks = task_service.search(
            query=args.get('q', ''),
            status=args.get('status', ''),
            priority=args.get('priority', ''),
            user_id=args.get('user_id', ''),
        )
        return jsonify([task_to_dict(t) for t in tasks]), 200

    @bp.route('/tasks/stats', methods=['GET'])
    @require_auth
    def task_stats():
        return jsonify(task_service.stats()), 200

    return bp
