"""Conversão de query params (entrada HTTP) com erro 400 em vez de 500."""
from flask import request

from models.errors import ValidationError

MAX_PER_PAGE = 100


def int_arg(name):
    raw = request.args.get(name, '')
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        raise ValidationError(f'Parâmetro {name} inválido')


def pagination():
    """Paginação opt-in: sem ?page, devolve None (lista inteira, contrato original)."""
    page = int_arg('page')
    if page is None:
        return None
    per_page = int_arg('per_page') or 20
    if page < 1 or not 1 <= per_page <= MAX_PER_PAGE:
        raise ValidationError(f'Paginação inválida: page >= 1 e per_page entre 1 e {MAX_PER_PAGE}')
    return per_page, (page - 1) * per_page
