import sqlite3

from models.errors import ValidationError
from models.usuario import Usuario

EMAIL_DUPLICADO = "Email já cadastrado"


class UsuarioRepository:
    def __init__(self, db):
        self.db = db

    def listar(self) -> list[Usuario]:
        return [Usuario.from_row(r) for r in self.db.consultar("SELECT * FROM usuarios")]

    def buscar_por_id(self, usuario_id: int) -> Usuario | None:
        row = self.db.consultar_um("SELECT * FROM usuarios WHERE id = ?", (usuario_id,))
        return Usuario.from_row(row) if row else None

    def buscar_por_email(self, email: str) -> Usuario | None:
        row = self.db.consultar_um("SELECT * FROM usuarios WHERE email = ?", (email,))
        return Usuario.from_row(row) if row else None

    def inserir(self, nome: str, email: str, senha_hash: str, tipo: str) -> int:
        try:
            cur = self.db.executar(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, senha_hash, tipo),
            )
        except sqlite3.IntegrityError:  # índice UNIQUE: cadastro concorrente com o mesmo email
            raise ValidationError(EMAIL_DUPLICADO) from None
        return cur.lastrowid
