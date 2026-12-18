"""Entidade Usuario e as regras de senha."""
from dataclasses import dataclass

from werkzeug.security import check_password_hash, generate_password_hash

from models.constantes import SENHA_MIN_LEN, TIPO_ADMIN, TIPO_CLIENTE
from models.errors import ValidationError

# formato do werkzeug: "<método>:<params>$<salt>$<hash>"
_PREFIXOS_HASH = ("scrypt:", "pbkdf2:")


def hash_senha(senha: str) -> str:
    return generate_password_hash(senha)


def eh_hash_de_senha(valor) -> bool:
    return isinstance(valor, str) and valor.startswith(_PREFIXOS_HASH) and valor.count("$") >= 2


@dataclass
class Usuario:
    id: int | None
    nome: str
    email: str
    senha: str  # sempre hash
    tipo: str = TIPO_CLIENTE
    criado_em: str | None = None

    @classmethod
    def from_row(cls, row) -> "Usuario":
        return cls(
            id=row["id"], nome=row["nome"], email=row["email"], senha=row["senha"],
            tipo=row["tipo"], criado_em=row["criado_em"],
        )

    @staticmethod
    def tipo_eh_admin(tipo: str) -> bool:
        return tipo == TIPO_ADMIN

    @staticmethod
    def validar_senha(senha: str) -> None:
        if len(senha) < SENHA_MIN_LEN:
            raise ValidationError(f"Senha deve ter ao menos {SENHA_MIN_LEN} caracteres")

    def verificar_senha(self, senha: str) -> bool:
        return eh_hash_de_senha(self.senha) and check_password_hash(self.senha, senha)
