"""Composition root: monta dependências, registra rotas e middlewares. Sem regra, sem SQL."""
import logging
from contextlib import closing

from flask import Flask
from flask_cors import CORS
from werkzeug.security import generate_password_hash

from config.settings import Settings
from controllers.pedido_controller import PedidoController
from controllers.produto_controller import ProdutoController
from controllers.relatorio_controller import RelatorioController
from controllers.sistema_controller import SistemaController
from controllers.usuario_controller import UsuarioController
from infra import schema
from infra.database import Database
from infra.notificador import Notificador
from infra.tokens import TokenService
from middlewares.error_handler import register_error_handlers
from models.pedido_repository import PedidoRepository
from models.produto_repository import ProdutoRepository
from models.sistema_repository import SistemaRepository
from models.usuario_repository import UsuarioRepository
from views.admin_routes import make_admin_routes
from views.pedido_routes import make_pedido_routes
from views.produto_routes import make_produto_routes
from views.relatorio_routes import make_relatorio_routes
from views.sistema_routes import make_sistema_routes
from views.usuario_routes import make_usuario_routes

log = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> Flask:
    settings = settings or Settings()

    db = Database(settings.DB_PATH)
    with closing(db.conectar()) as conn:
        schema.inicializar(conn, settings.ADMIN_SEED_PASSWORD, settings.CLIENTE_SEED_PASSWORD,
                           proteger_senha=generate_password_hash)

    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.SECRET_KEY
    app.config["DEBUG"] = settings.DEBUG
    CORS(app, origins=settings.CORS_ORIGINS)
    db.init_app(app)

    produtos = ProdutoRepository(db)
    pedidos = PedidoRepository(db)
    usuarios = UsuarioRepository(db)
    sistema = SistemaRepository(db)

    tokens = TokenService(settings.SECRET_KEY, settings.TOKEN_MAX_AGE)
    app.extensions["tokens"] = tokens

    register_error_handlers(app)
    app.register_blueprint(make_sistema_routes(SistemaController(sistema)))
    app.register_blueprint(make_produto_routes(ProdutoController(produtos)))
    app.register_blueprint(make_usuario_routes(UsuarioController(usuarios), tokens))
    app.register_blueprint(make_pedido_routes(PedidoController(pedidos, produtos, Notificador())))
    app.register_blueprint(make_relatorio_routes(RelatorioController(pedidos)))
    app.register_blueprint(make_admin_routes(SistemaController(sistema)))
    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = Settings()
    app = create_app(settings)
    log.info("Servidor iniciado em http://%s:%s", settings.HOST, settings.PORT)
    app.run(host=settings.HOST, port=settings.PORT, debug=settings.DEBUG)
