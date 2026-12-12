class SistemaRepository:
    def __init__(self, db):
        self.db = db

    def contagens(self) -> dict:
        row = self.db.consultar_um("""
            SELECT (SELECT COUNT(*) FROM produtos) AS produtos,
                   (SELECT COUNT(*) FROM usuarios) AS usuarios,
                   (SELECT COUNT(*) FROM pedidos)  AS pedidos
        """)
        return dict(row)

    def resetar(self) -> None:
        with self.db.transacao() as conn:
            conn.execute("DELETE FROM itens_pedido")
            conn.execute("DELETE FROM pedidos")
            conn.execute("DELETE FROM produtos")
            conn.execute("DELETE FROM usuarios")
