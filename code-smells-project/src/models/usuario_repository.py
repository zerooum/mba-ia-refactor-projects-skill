"""Persistência de Usuario. Toda query é parametrizada."""
import sqlite3

from models.constantes import TIPO_CLIENTE
from models.errors import ValidationError
from models.usuario import Usuario


class UsuarioRepository:
    def __init__(self, db):
        self.db = db

    def listar(self, limite: int = -1, offset: int = 0) -> list[Usuario]:
        rows = self.db.query("SELECT * FROM usuarios ORDER BY id LIMIT ? OFFSET ?", (limite, offset))
        return [Usuario.from_row(r) for r in rows]

    def buscar_por_id(self, usuario_id: int) -> Usuario | None:
        row = self.db.query_one("SELECT * FROM usuarios WHERE id = ?", (usuario_id,))
        return Usuario.from_row(row) if row else None

    def buscar_por_email(self, email: str) -> Usuario | None:
        row = self.db.query_one("SELECT * FROM usuarios WHERE email = ?", (email,))
        return Usuario.from_row(row) if row else None

    def inserir(self, nome, email, senha_hash, tipo=TIPO_CLIENTE) -> int:
        try:
            cursor = self.db.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, senha_hash, tipo),
            )
        except sqlite3.IntegrityError:  # índice UNIQUE em email (corrida entre dois cadastros)
            raise ValidationError("Email já cadastrado")
        return cursor.lastrowid
