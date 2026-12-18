"""Rate limit (BC-7): limita tentativas de login por IP."""
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


def criar_limitador_de_login(app, limite: str):
    limiter = Limiter(get_remote_address, app=app, storage_uri="memory://")
    return limiter.limit(limite)
