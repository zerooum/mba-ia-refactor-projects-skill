from flask import Blueprint, jsonify

from middlewares.auth import require_owner_or_admin, require_role
from models.constants import ADMIN_ROLE


def make_report_routes(report_service):
    bp = Blueprint('reports', __name__)

    @bp.route('/reports/summary', methods=['GET'])
    @require_role(ADMIN_ROLE)
    def summary_report():
        return jsonify(report_service.summary()), 200

    @bp.route('/reports/user/<int:user_id>', methods=['GET'])
    @require_owner_or_admin('user_id')
    def user_report(user_id):
        return jsonify(report_service.user_report(user_id)), 200

    return bp
