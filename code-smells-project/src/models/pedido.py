from dataclasses import dataclass, field


@dataclass
class ItemPedido:
    produto_id: int
    quantidade: int
    preco_unitario: float
    produto_nome: str | None = None


@dataclass
class Pedido:
    id: int
    usuario_id: int
    status: str
    total: float
    criado_em: str | None = None
    itens: list[ItemPedido] = field(default_factory=list)
