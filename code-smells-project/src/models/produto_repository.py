"""Persistência de Produto. Toda query é parametrizada."""
import json
from models.produto import Produto


class ProdutoRepository:
    def __init__(self, db):
        self.db = db

    def listar(self, limite: int = -1, offset: int = 0) -> list[Produto]:
        rows = self.db.query("SELECT * FROM produtos ORDER BY id LIMIT ? OFFSET ?", (limite, offset))
        return [Produto.from_row(r) for r in rows]

    def buscar_por_id(self, produto_id: int) -> Produto | None:
        row = self.db.query_one("SELECT * FROM produtos WHERE id = ?", (produto_id,))
        return Produto.from_row(row) if row else None

    def buscar_por_ids(self, ids) -> dict[int, Produto]:
        rows = self.db.query("SELECT * FROM produtos WHERE id IN (SELECT value FROM json_each(?))", (json.dumps(list(ids)),))
        return {r["id"]: Produto.from_row(r) for r in rows}

    def buscar(self, termo=None, categoria=None, preco_min=None, preco_max=None) -> list[Produto]:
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
        return [Produto.from_row(r) for r in self.db.query(sql, params)]

    def inserir(self, nome, descricao, preco, estoque, categoria) -> int:
        cursor = self.db.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, preco, estoque, categoria),
        )
        return cursor.lastrowid

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria) -> None:
        self.db.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (nome, descricao, preco, estoque, categoria, produto_id),
        )

    def remover(self, produto_id: int) -> None:
        self.db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
