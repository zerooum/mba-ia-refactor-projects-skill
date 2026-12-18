"""Entidades Pedido e ItemPedido e as regras de cálculo do domínio de vendas."""
from dataclasses import dataclass, field

from models.constantes import FAIXAS_DESCONTO, STATUS_PEDIDO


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
    criado_em: str | None = None
    itens: list[ItemPedido] = field(default_factory=list)

    @staticmethod
    def status_valido(status: str) -> bool:
        return status in STATUS_PEDIDO


def calcular_total(itens: list[ItemPedido]) -> float:
    total = 0
    for item in itens:
        total += item.preco_unitario * item.quantidade
    return total


def calcular_desconto(faturamento: float) -> float:
    for minimo, taxa in FAIXAS_DESCONTO:
        if faturamento > minimo:
            return faturamento * taxa
    return 0
