from dataclasses import dataclass

from models.constantes import CATEGORIAS_VALIDAS, NOME_PRODUTO_MAX, NOME_PRODUTO_MIN
from models.errors import ValidacaoError


@dataclass
class Produto:
    id: int
    nome: str
    descricao: str
    preco: float
    estoque: int
    categoria: str
    ativo: int
    criado_em: str

    @classmethod
    def from_row(cls, row):
        return cls(
            id=row["id"],
            nome=row["nome"],
            descricao=row["descricao"],
            preco=row["preco"],
            estoque=row["estoque"],
            categoria=row["categoria"],
            ativo=row["ativo"],
            criado_em=row["criado_em"],
        )


def validar_produto(nome, preco, estoque, categoria):
    """Invariantes de Produto. Levanta ValidacaoError com a mensagem do domínio."""
    if preco < 0:
        raise ValidacaoError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidacaoError("Estoque não pode ser negativo")
    if len(nome) < NOME_PRODUTO_MIN:
        raise ValidacaoError("Nome muito curto")
    if len(nome) > NOME_PRODUTO_MAX:
        raise ValidacaoError("Nome muito longo")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidacaoError(f"Categoria inválida. Válidas: {CATEGORIAS_VALIDAS}")
