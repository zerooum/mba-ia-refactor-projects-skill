"""Guards de rota (matriz T-16): autenticado, admin, dono-ou-admin."""
from functools import wraps

from flask import current_app, g, request

from models.errors import ForbiddenError, UnauthorizedError
from models.usuario import Usuario

_PREFIXO = "Bearer "


def _autenticar() -> dict:
    header = request.headers.get("Authorization", "")
    if not header.startswith(_PREFIXO):
        raise UnauthorizedError("Credencial ausente")
    g.usuario = current_app.extensions["tokens"].validar(header[len(_PREFIXO):])
    return g.usuario


def garantir_dono_ou_admin(usuario_id: int) -> None:
    ator = g.usuario
    if not Usuario.tipo_eh_admin(ator["tipo"]) and ator["id"] != usuario_id:
        raise ForbiddenError("Acesso negado")


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        _autenticar()
        return fn(*args, **kwargs)
    return wrapper


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not Usuario.tipo_eh_admin(_autenticar()["tipo"]):
            raise ForbiddenError("Acesso negado")
        return fn(*args, **kwargs)
    return wrapper


def require_owner_or_admin(param: str):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            _autenticar()
            garantir_dono_ou_admin(kwargs[param])
            return fn(*args, **kwargs)
        return wrapper
    return decorator
