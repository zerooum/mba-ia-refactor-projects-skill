"""Guards de rota (matriz T-16). O usuário autenticado fica em g.current_user."""
from functools import wraps

from flask import current_app, g, request

from models.errors import ForbiddenError, UnauthorizedError

BEARER_PREFIX = 'Bearer '


def _authenticate():
    header = request.headers.get('Authorization', '')
    if not header.startswith(BEARER_PREFIX):
        raise UnauthorizedError('Autenticação necessária')
    g.current_user = current_app.extensions['auth'].resolve_user(header[len(BEARER_PREFIX):])
    return g.current_user


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        _authenticate()
        return fn(*args, **kwargs)
    return wrapper


def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not _authenticate().is_admin():
            raise ForbiddenError('Acesso negado')
        return fn(*args, **kwargs)
    return wrapper


def require_owner_or_admin(param):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = _authenticate()
            if not user.is_admin() and user.id != kwargs[param]:
                raise ForbiddenError('Acesso negado')
            return fn(*args, **kwargs)
        return wrapper
    return decorator
