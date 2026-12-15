import sqlite3

_SQL_CONTAGENS = {
    "produtos": "SELECT COUNT(*) FROM produtos",
    "usuarios": "SELECT COUNT(*) FROM usuarios",
    "pedidos": "SELECT COUNT(*) FROM pedidos",
}

_SQL_RESET = (
    "DELETE FROM itens_pedido",
    "DELETE FROM pedidos",
    "DELETE FROM produtos",
    "DELETE FROM usuarios",
)


class SistemaRepository:
    def __init__(self, db):
        self.db = db

    def contagens(self):
        """Contagem por tabela, ou None se o banco não responder."""
        try:
            self.db.consultar_um("SELECT 1")
            return {tabela: self.db.consultar_um(sql)[0] for tabela, sql in _SQL_CONTAGENS.items()}
        except sqlite3.Error:
            return None

    def resetar(self):
        with self.db.transacao() as conexao:
            for sql in _SQL_RESET:
                conexao.execute(sql)
