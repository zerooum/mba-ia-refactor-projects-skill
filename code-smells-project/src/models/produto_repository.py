from models.produto import Produto


class ProdutoRepository:
    def __init__(self, db):
        self.db = db

    def listar(self) -> list[Produto]:
        return [Produto.from_row(r) for r in self.db.consultar("SELECT * FROM produtos")]

    def buscar_por_id(self, produto_id: int) -> Produto | None:
        row = self.db.consultar_um("SELECT * FROM produtos WHERE id = ?", (produto_id,))
        return Produto.from_row(row) if row else None

    def buscar_por_ids(self, ids: list[int]) -> dict[int, Produto]:
        if not ids:
            return {}
        marcadores = ", ".join("?" for _ in ids)
        rows = self.db.consultar(f"SELECT * FROM produtos WHERE id IN ({marcadores})", tuple(ids))
        return {r["id"]: Produto.from_row(r) for r in rows}

    def inserir(self, nome: str, descricao: str, preco: float, estoque: int, categoria: str) -> int:
        cur = self.db.executar(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, preco, estoque, categoria),
        )
        return cur.lastrowid

    def atualizar(self, produto_id: int, nome: str, descricao: str, preco: float, estoque: int,
                  categoria: str) -> None:
        self.db.executar(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (nome, descricao, preco, estoque, categoria, produto_id),
        )

    def remover(self, produto_id: int) -> None:
        self.db.executar("DELETE FROM produtos WHERE id = ?", (produto_id,))

    def buscar(self, termo: str, categoria: str | None, preco_min: float | None,
               preco_max: float | None) -> list[Produto]:
        sql, params = "SELECT * FROM produtos WHERE 1=1", []
        if termo:
            sql += " AND (nome LIKE ? OR descricao LIKE ?)"
            params += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            sql += " AND categoria = ?"
            params.append(categoria)
        if preco_min:
            sql += " AND preco >= ?"
            params.append(preco_min)
        if preco_max:
            sql += " AND preco <= ?"
            params.append(preco_max)
        return [Produto.from_row(r) for r in self.db.consultar(sql, tuple(params))]
