import logging

from flask import Blueprint, g, jsonify, request

from middlewares.auth import require_auth
from routes import serializers
from routes.params import int_arg, pagination

log = logging.getLogger(__name__)


def make_task_routes(task_service):
    bp = Blueprint('tasks', __name__)

    @bp.route('/tasks', methods=['GET'])
    @require_auth
    def get_tasks():
        return jsonify([serializers.task_list_item(t) for t in task_service.list_tasks(pagination())]), 200

    @bp.route('/tasks/<int:task_id>', methods=['GET'])
    @require_auth
    def get_task(task_id):
        return jsonify(serializers.task_detail(task_service.get_task(task_id))), 200

    @bp.route('/tasks', methods=['POST'])
    @require_auth
    def create_task():
        task = task_service.create_task(request.get_json())
        log.info("Task criada: %s - %s", task.id, task.title)
        return jsonify(task.to_dict()), 201

    @bp.route('/tasks/<int:task_id>', methods=['PUT'])
    @require_auth
    def update_task(task_id):
        task = task_service.update_task(task_id, request.get_json(), g.current_user)
        log.info("Task atualizada: %s", task.id)
        return jsonify(task.to_dict()), 200

    @bp.route('/tasks/<int:task_id>', methods=['DELETE'])
    @require_auth
    def delete_task(task_id):
        task_service.delete_task(task_id, g.current_user)
        log.info("Task deletada: %s", task_id)
        return jsonify({'message': 'Task deletada com sucesso'}), 200

    @bp.route('/tasks/search', methods=['GET'])
    @require_auth
    def search_tasks():
        results = task_service.search(
            text=request.args.get('q', '') or None,
            status=request.args.get('status', '') or None,
            priority=int_arg('priority'),
            user_id=int_arg('user_id'),
        )
        return jsonify([t.to_dict() for t in results]), 200

    @bp.route('/tasks/stats', methods=['GET'])
    @require_auth
    def task_stats():
        return jsonify(task_service.stats()), 200

    return bp
