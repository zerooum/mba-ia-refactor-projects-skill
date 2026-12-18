"""Persistência de Pedido. Escrita composta numa transação; leitura sem N+1."""
from models.constantes import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE
from models.errors import ValidationError
from models.pedido import ItemPedido, Pedido

_SELECT_PEDIDOS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.nome AS produto_nome
      FROM pedidos p
      LEFT JOIN itens_pedido i ON i.pedido_id = p.id
      LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def _agrupar(rows) -> list[Pedido]:
    pedidos: dict[int, Pedido] = {}
    for r in rows:
        pedido = pedidos.get(r["id"])
        if pedido is None:
            pedido = pedidos[r["id"]] = Pedido(
                id=r["id"], usuario_id=r["usuario_id"], status=r["status"], total=r["total"], criado_em=r["criado_em"],
            )
        if r["item_id"] is not None:
            pedido.itens.append(ItemPedido(
                produto_id=r["produto_id"],
                produto_nome=r["produto_nome"] if r["produto_nome"] is not None else "Desconhecido",
                quantidade=r["quantidade"],
                preco_unitario=r["preco_unitario"],
            ))
    return list(pedidos.values())


class PedidoRepository:
    def __init__(self, db):
        self.db = db

    def criar(self, usuario_id: int, status: str, total: float, itens: list[ItemPedido]) -> int:
        """Insere pedido + itens e baixa o estoque atomicamente. Estoque insuficiente → rollback."""
        with self.db.transacao() as conexao:
            pedido_id = conexao.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
                (usuario_id, status, total),
            ).lastrowid
            for item in itens:
                baixados = conexao.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                    (item.quantidade, item.produto_id, item.quantidade),
                ).rowcount
                if baixados == 0:
                    raise ValidationError(f"Estoque insuficiente para {item.produto_nome}")
                conexao.execute(
                    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                    (pedido_id, item.produto_id, item.quantidade, item.preco_unitario),
                )
        return pedido_id

    def listar(self, usuario_id: int | None = None, limite: int = -1, offset: int = 0) -> list[Pedido]:
        """Pagina por pedido (não por linha do JOIN). limite -1 = sem limite."""
        rows = self.db.query(
            _SELECT_PEDIDOS + """
             WHERE p.id IN (SELECT id FROM pedidos WHERE ? IS NULL OR usuario_id = ? ORDER BY id LIMIT ? OFFSET ?)
             ORDER BY p.id, i.id""",
            (usuario_id, usuario_id, limite, offset),
        )
        return _agrupar(rows)

    def atualizar_status(self, pedido_id: int, status: str) -> bool:
        return self.db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id)).rowcount > 0

    def resumo_vendas(self) -> dict:
        row = self.db.query_one("""
            SELECT COUNT(*) AS total_pedidos,
                   COALESCE(SUM(total), 0) AS faturamento,
                   COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0) AS pendentes,
                   COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0) AS aprovados,
                   COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0) AS cancelados
              FROM pedidos
        """, (STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO))
        return dict(row)
