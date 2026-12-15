import sqlite3

from models.errors import ConflitoError
from models.usuario import Usuario


class UsuarioRepository:
    def __init__(self, db):
        self.db = db

    def listar(self):
        return [Usuario.from_row(r) for r in self.db.consultar("SELECT * FROM usuarios")]

    def buscar_por_id(self, usuario_id):
        row = self.db.consultar_um("SELECT * FROM usuarios WHERE id = ?", (usuario_id,))
        return Usuario.from_row(row) if row else None

    def buscar_por_email(self, email):
        row = self.db.consultar_um("SELECT * FROM usuarios WHERE email = ?", (email,))
        return Usuario.from_row(row) if row else None

    def inserir(self, nome, email, senha_hash, tipo):
        try:
            cursor = self.db.executar(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, senha_hash, tipo),
            )
        except sqlite3.IntegrityError:
            raise ConflitoError("Email já cadastrado")
        return cursor.lastrowid
