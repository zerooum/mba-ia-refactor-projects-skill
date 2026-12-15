"""Guards de rota: exigem credencial (T-16)."""
from functools import wraps

from flask import current_app, g, request

from models.errors import NaoAutorizadoError, ProibidoError
from models.usuario import garantir_dono_ou_admin, tipo_eh_admin


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            raise NaoAutorizadoError("Credencial ausente")
        g.usuario = current_app.extensions["tokens"].validar(header[len("Bearer "):])
        return fn(*args, **kwargs)
    return wrapper


def require_admin(fn):
    @wraps(fn)
    @require_auth
    def wrapper(*args, **kwargs):
        if not tipo_eh_admin(g.usuario.get("tipo")):
            raise ProibidoError("Acesso negado")
        return fn(*args, **kwargs)
    return wrapper


def require_owner_or_admin(param):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            garantir_dono_ou_admin(g.usuario, kwargs[param])
            return fn(*args, **kwargs)
        return wrapper
    return decorator
