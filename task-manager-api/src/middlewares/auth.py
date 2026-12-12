"""Guards de rota. 401 = sem credencial válida; 403 = credencial válida sem permissão."""
from functools import wraps

from flask import current_app, g, request

from models.constants import ADMIN_ROLE
from models.errors import ForbiddenError, UnauthorizedError


def current_user_optional():
    """Payload do token se houver header Authorization; None se anônimo. Header inválido → 401."""
    header = request.headers.get('Authorization', '')
    if not header:
        return None
    if not header.startswith('Bearer '):
        raise UnauthorizedError('Credencial ausente')
    return current_app.extensions['auth'].validate_token(header[len('Bearer '):])


def is_admin(actor):
    return bool(actor) and actor.get('role') == ADMIN_ROLE


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        actor = current_user_optional()
        if actor is None:
            raise UnauthorizedError('Credencial ausente')
        g.current_user = actor
        return fn(*args, **kwargs)
    return wrapper


def require_role(role):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            if g.current_user.get('role') != role:
                raise ForbiddenError('Acesso negado')
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def require_owner_or_admin(param):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            if not is_admin(g.current_user) and g.current_user.get('id') != kwargs[param]:
                raise ForbiddenError('Acesso negado')
            return fn(*args, **kwargs)
        return wrapper
    return decorator
