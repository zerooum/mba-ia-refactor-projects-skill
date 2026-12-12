from models.errors import ValidationError
from models.pedido import ItemPedido, Pedido

STATUS_INICIAL = "pendente"


class PedidoRepository:
    def __init__(self, db):
        self.db = db

    def criar(self, usuario_id: int, itens: list[ItemPedido], total: float) -> int:
        """Grava pedido, itens e baixa de estoque numa transação só.

        O decremento é condicional (`estoque >= ?`): se outra compra consumiu o estoque
        entre a checagem e a gravação, nada é persistido.
        """
        with self.db.transacao() as conn:
            pedido_id = conn.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
                (usuario_id, STATUS_INICIAL, total),
            ).lastrowid
            for item in itens:
                conn.execute(
                    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) "
                    "VALUES (?, ?, ?, ?)",
                    (pedido_id, item.produto_id, item.quantidade, item.preco_unitario),
                )
                baixados = conn.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                    (item.quantidade, item.produto_id, item.quantidade),
                ).rowcount
                if baixados == 0:
                    raise ValidationError(f"Estoque insuficiente para {item.produto_nome}")
        return pedido_id

    def listar(self, usuario_id: int | None = None) -> list[Pedido]:
        """Pedidos com itens e nome do produto em uma query (antes: 1 + N + M)."""
        sql = """
            SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
                   i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
                   pr.nome AS produto_nome
              FROM pedidos p
              LEFT JOIN itens_pedido i ON i.pedido_id = p.id
              LEFT JOIN produtos pr ON pr.id = i.produto_id
        """
        params: tuple = ()
        if usuario_id is not None:
            sql += " WHERE p.usuario_id = ?"
            params = (usuario_id,)
        sql += " ORDER BY p.id, i.id"

        pedidos: dict[int, Pedido] = {}
        for r in self.db.consultar(sql, params):
            pedido = pedidos.get(r["id"])
            if pedido is None:
                pedido = Pedido(r["id"], r["usuario_id"], r["status"], r["total"], r["criado_em"])
                pedidos[r["id"]] = pedido
            if r["item_id"] is not None:
                pedido.itens.append(ItemPedido(
                    produto_id=r["produto_id"],
                    quantidade=r["quantidade"],
                    preco_unitario=r["preco_unitario"],
                    produto_nome=r["produto_nome"],
                ))
        return list(pedidos.values())

    def atualizar_status(self, pedido_id: int, status: str) -> None:
        self.db.executar("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id))

    def resumo_vendas(self) -> dict:
        """Contagens e faturamento em uma agregação (antes: 5 queries)."""
        row = self.db.consultar_um("""
            SELECT COUNT(*) AS total_pedidos,
                   COALESCE(SUM(total), 0) AS faturamento,
                   COALESCE(SUM(CASE WHEN status = 'pendente' THEN 1 ELSE 0 END), 0) AS pendentes,
                   COALESCE(SUM(CASE WHEN status = 'aprovado' THEN 1 ELSE 0 END), 0) AS aprovados,
                   COALESCE(SUM(CASE WHEN status = 'cancelado' THEN 1 ELSE 0 END), 0) AS cancelados
              FROM pedidos
        """)
        return dict(row)
