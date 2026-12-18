"""Entidade Produto e seus invariantes."""
from dataclasses import dataclass

from models.constantes import CATEGORIAS_VALIDAS, NOME_PRODUTO_MAX, NOME_PRODUTO_MIN
from models.errors import ValidationError


@dataclass
class Produto:
    id: int | None
    nome: str
    descricao: str
    preco: float
    estoque: int
    categoria: str
    ativo: int = 1
    criado_em: str | None = None

    @classmethod
    def from_row(cls, row) -> "Produto":
        return cls(
            id=row["id"], nome=row["nome"], descricao=row["descricao"], preco=row["preco"],
            estoque=row["estoque"], categoria=row["categoria"], ativo=row["ativo"], criado_em=row["criado_em"],
        )

    @staticmethod
    def validar(nome: str, preco: float, estoque: int, categoria: str) -> None:
        """Invariantes de produto, iguais para criação e atualização."""
        if preco < 0:
            raise ValidationError("Preço não pode ser negativo")
        if estoque < 0:
            raise ValidationError("Estoque não pode ser negativo")
        if len(nome) < NOME_PRODUTO_MIN:
            raise ValidationError("Nome muito curto")
        if len(nome) > NOME_PRODUTO_MAX:
            raise ValidationError("Nome muito longo")
        if categoria not in CATEGORIAS_VALIDAS:
            raise ValidationError(f"Categoria inválida. Válidas: {list(CATEGORIAS_VALIDAS)}")
