from models.errors import ValidacaoError
from models.pedido import ItemPedido, Pedido

_SQL_PEDIDOS_COM_ITENS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario,
           pr.nome AS produto_nome, i.id AS item_id
      FROM pedidos p
      LEFT JOIN itens_pedido i ON i.pedido_id = p.id
      LEFT JOIN produtos pr    ON pr.id = i.produto_id
"""


class PedidoRepository:
    def __init__(self, db):
        self.db = db

    def criar(self, usuario_id, itens, status_inicial):
        """Cria pedido, itens e baixa estoque numa única transação."""
        with self.db.transacao() as conexao:
            total = 0
            precos = []
            for item in itens:
                produto = conexao.execute(
                    "SELECT nome, preco, estoque FROM produtos WHERE id = ?", (item["produto_id"],)
                ).fetchone()
                if produto is None:
                    raise ValidacaoError(f"Produto {item['produto_id']} não encontrado")
                if produto["estoque"] < item["quantidade"]:
                    raise ValidacaoError(f"Estoque insuficiente para {produto['nome']}")
                total += produto["preco"] * item["quantidade"]
                precos.append((produto["nome"], produto["preco"]))

            pedido_id = conexao.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
                (usuario_id, status_inicial, total),
            ).lastrowid

            for item, (nome, preco) in zip(itens, precos):
                conexao.execute(
                    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                    (pedido_id, item["produto_id"], item["quantidade"], preco),
                )
                baixados = conexao.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                    (item["quantidade"], item["produto_id"], item["quantidade"]),
                ).rowcount
                if baixados == 0:
                    raise ValidacaoError(f"Estoque insuficiente para {nome}")
        return pedido_id, total

    def listar(self, usuario_id=None):
        sql, params = _SQL_PEDIDOS_COM_ITENS, ()
        if usuario_id is not None:
            sql += " WHERE p.usuario_id = ?"
            params = (usuario_id,)
        sql += " ORDER BY p.id, i.id"
        pedidos = {}
        for row in self.db.consultar(sql, params):
            pedido = pedidos.get(row["id"])
            if pedido is None:
                pedido = Pedido(
                    id=row["id"],
                    usuario_id=row["usuario_id"],
                    status=row["status"],
                    total=row["total"],
                    criado_em=row["criado_em"],
                )
                pedidos[row["id"]] = pedido
            if row["item_id"] is not None:
                pedido.itens.append(ItemPedido(
                    produto_id=row["produto_id"],
                    produto_nome=row["produto_nome"] if row["produto_nome"] is not None else "Desconhecido",
                    quantidade=row["quantidade"],
                    preco_unitario=row["preco_unitario"],
                ))
        return list(pedidos.values())

    def atualizar_status(self, pedido_id, novo_status):
        self.db.executar("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))

    def resumo_vendas(self, pendente, aprovado, cancelado):
        """(total de pedidos, faturamento, pendentes, aprovados, cancelados) em uma query."""
        row = self.db.consultar_um(
            """
            SELECT COUNT(*),
                   SUM(total),
                   COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0),
                   COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0),
                   COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0)
              FROM pedidos
            """,
            (pendente, aprovado, cancelado),
        )
        return tuple(row)
