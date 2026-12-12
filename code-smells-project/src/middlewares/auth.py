"""Guards de rota. 401 = sem credencial válida; 403 = credencial válida sem permissão."""
from functools import wraps

from flask import current_app, g, request

from models.constantes import TIPO_ADMIN
from models.errors import ForbiddenError, UnauthorizedError

PREFIXO_BEARER = "Bearer "


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith(PREFIXO_BEARER):
            raise UnauthorizedError("Credencial ausente")
        g.usuario = current_app.extensions["tokens"].validar(header[len(PREFIXO_BEARER):])
        return fn(*args, **kwargs)
    return wrapper


def _is_admin() -> bool:
    return g.usuario["tipo"] == TIPO_ADMIN


def require_role(papel: str):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            if g.usuario["tipo"] != papel:
                raise ForbiddenError("Acesso negado")
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def require_owner_or_admin(param: str, origem: str = "path"):
    """Dono do recurso ou admin. `origem="body"` lê o id do corpo JSON (ex.: usuario_id do pedido)."""
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            if origem == "body":
                dados = request.get_json(silent=True)
                dono = dados.get(param) if isinstance(dados, dict) else None
            else:
                dono = kwargs[param]
            if not _is_admin() and g.usuario["id"] != dono:
                raise ForbiddenError("Acesso negado")
            return fn(*args, **kwargs)
        return wrapper
    return decorator
