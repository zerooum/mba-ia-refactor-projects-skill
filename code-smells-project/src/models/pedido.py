from dataclasses import dataclass, field

from models.constantes import FAIXAS_DESCONTO


@dataclass
class ItemPedido:
    produto_id: int
    produto_nome: str
    quantidade: int
    preco_unitario: float


@dataclass
class Pedido:
    id: int
    usuario_id: int
    status: str
    total: float
    criado_em: str
    itens: list = field(default_factory=list)


def calcular_desconto(faturamento):
    """Desconto aplicável sobre o faturamento, pela primeira faixa atingida."""
    for minimo, taxa in FAIXAS_DESCONTO:
        if faturamento > minimo:
            return faturamento * taxa
    return 0
