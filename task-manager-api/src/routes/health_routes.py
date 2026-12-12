import datetime

from flask import Blueprint


def make_health_routes():
    bp = Blueprint('health', __name__)

    @bp.route('/health')
    def health():
        return {'status': 'ok', 'timestamp': str(datetime.datetime.now())}

    @bp.route('/')
    def index():
        return {'message': 'Task Manager API', 'version': '1.0'}

    return bp
