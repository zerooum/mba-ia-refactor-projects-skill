from dataclasses import dataclass

from werkzeug.security import check_password_hash, generate_password_hash

from models.constantes import TIPO_ADMIN
from models.errors import ProibidoError, ValidacaoError

SENHA_MIN_LEN = 8


@dataclass
class Usuario:
    id: int
    nome: str
    email: str
    senha_hash: str
    tipo: str
    criado_em: str

    @classmethod
    def from_row(cls, row):
        return cls(
            id=row["id"],
            nome=row["nome"],
            email=row["email"],
            senha_hash=row["senha"],
            tipo=row["tipo"],
            criado_em=row["criado_em"],
        )

    def verificar_senha(self, senha):
        return check_password_hash(self.senha_hash or "", senha)


def hash_senha(senha):
    return generate_password_hash(senha)


def validar_politica_senha(senha):
    if len(senha) < SENHA_MIN_LEN:
        raise ValidacaoError(f"Senha deve ter ao menos {SENHA_MIN_LEN} caracteres")


def tipo_eh_admin(tipo):
    """Regra única de papel administrativo (entidade, token ou dict)."""
    return tipo == TIPO_ADMIN


def garantir_dono_ou_admin(ator, usuario_id):
    """`ator` é o dict do token ({"id", "tipo"}). Levanta ProibidoError se não puder agir por usuario_id."""
    if not tipo_eh_admin(ator.get("tipo")) and ator.get("id") != usuario_id:
        raise ProibidoError("Acesso negado")
