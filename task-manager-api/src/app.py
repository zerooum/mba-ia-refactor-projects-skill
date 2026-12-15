"""Composition root: monta config, dependências e rotas. Sem regra de negócio."""
import logging

from flask import Flask
from flask_cors import CORS

from config.settings import INSTANCE_PATH, Settings
from infra.database import db
from middlewares.error_handler import register_error_handlers
from models.category_repository import CategoryRepository
from models.task_repository import TaskRepository
from models.user_repository import UserRepository
from routes.category_routes import make_category_routes
from routes.report_routes import make_report_routes
from routes.system_routes import make_system_routes
from routes.task_routes import make_task_routes
from routes.user_routes import make_user_routes
from services.auth_service import AuthService
from services.category_service import CategoryService
from services.report_service import ReportService
from services.task_service import TaskService
from services.user_service import UserService


def create_app(settings=None):
    settings = settings or Settings()
    app = Flask(__name__, instance_path=INSTANCE_PATH)
    app.config.from_object(settings)

    CORS(app, origins=settings.CORS_ORIGINS)
    db.init_app(app)

    tasks = TaskRepository(db)
    users = UserRepository(db)
    categories = CategoryRepository(db)

    auth = AuthService(settings.SECRET_KEY, settings.TOKEN_MAX_AGE, users)
    app.extensions['auth'] = auth

    register_error_handlers(app)
    app.register_blueprint(make_system_routes())
    app.register_blueprint(make_task_routes(TaskService(tasks, users, categories)))
    app.register_blueprint(make_user_routes(UserService(users, tasks), auth))
    app.register_blueprint(make_report_routes(ReportService(tasks, users, categories)))
    app.register_blueprint(make_category_routes(CategoryService(categories, tasks)))

    with app.app_context():
        db.create_all()
    return app


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    application = create_app()
    application.run(
        debug=application.config['DEBUG'],
        host=application.config['HOST'],
        port=application.config['PORT'],
    )
