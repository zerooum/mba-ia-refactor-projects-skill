"""Conversores de URL. `<int:...>` sem teto deixa /produtos/99999999999999999999 chegar ao SQLite (OverflowError → 500)."""
from werkzeug.routing import IntegerConverter

from models.constantes import INTEIRO_MAX


class InteiroGravavel(IntegerConverter):
    """`<int:...>` limitado a INTEIRO_MAX: fora da faixa a rota não casa e a resposta é 404, como id inexistente."""

    def __init__(self, url_map, fixed_digits=0, min=None, max=INTEIRO_MAX, signed=False):
        super().__init__(url_map, fixed_digits=fixed_digits, min=min, max=max, signed=signed)


def registrar_conversores(app) -> None:
    """Chame antes de registrar blueprints: a regra compila o conversor no momento em que é adicionada."""
    app.url_map.converters["int"] = InteiroGravavel
