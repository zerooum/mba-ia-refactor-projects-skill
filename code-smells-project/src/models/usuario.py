import re
from dataclasses import dataclass

from werkzeug.security import check_password_hash, generate_password_hash

from models.constantes import SENHA_MIN_LEN, TIPO_ADMIN, TIPO_CLIENTE
from models.errors import ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass
class Usuario:
    id: int | None
    nome: str
    email: str
    senha_hash: str
    tipo: str = TIPO_CLIENTE
    criado_em: str | None = None

    @classmethod
    def from_row(cls, row) -> "Usuario":
        return cls(
            id=row["id"],
            nome=row["nome"],
            email=row["email"],
            senha_hash=row["senha"],
            tipo=row["tipo"],
            criado_em=row["criado_em"],
        )

    @property
    def is_admin(self) -> bool:
        return self.tipo == TIPO_ADMIN

    @staticmethod
    def validar_email(email: str) -> None:
        if not EMAIL_RE.match(email):
            raise ValidationError("Email inválido")

    @staticmethod
    def gerar_hash(senha: str) -> str:
        """Política de senha + hash com salt (vale para senha nova)."""
        if len(senha) < SENHA_MIN_LEN:
            raise ValidationError(f"Senha deve ter ao menos {SENHA_MIN_LEN} caracteres")
        return generate_password_hash(senha)

    def verificar_senha(self, senha: str) -> bool:
        return check_password_hash(self.senha_hash, senha)  # comparação em tempo constante
