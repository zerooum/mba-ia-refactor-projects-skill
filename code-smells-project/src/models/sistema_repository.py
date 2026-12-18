"""Operações de sistema: contagens para o healthcheck e reset do banco."""

_RESET = (
    "DELETE FROM itens_pedido",
    "DELETE FROM pedidos",
    "DELETE FROM produtos",
    "DELETE FROM usuarios",
)


class SistemaRepository:
    def __init__(self, db):
        self.db = db

    def contagens(self) -> dict:
        row = self.db.query_one("""
            SELECT (SELECT COUNT(*) FROM produtos) AS produtos,
                   (SELECT COUNT(*) FROM usuarios) AS usuarios,
                   (SELECT COUNT(*) FROM pedidos) AS pedidos
        """)
        return dict(row)

    def resetar(self) -> None:
        with self.db.transacao() as conexao:
            for comando in _RESET:
                conexao.execute(comando)
