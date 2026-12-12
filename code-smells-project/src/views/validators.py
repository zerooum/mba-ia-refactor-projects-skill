"""Validação de formato da entrada HTTP (presença e tipo). Invariantes de domínio ficam nos models."""
from flask import request

from models.constantes import CATEGORIA_PADRAO
from models.errors import ValidationError


def _numero(valor) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _inteiro(valor) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool)


def corpo_json() -> dict | None:
    dados = request.get_json(silent=True)
    if dados is not None and not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    return dados


def produto_input() -> dict:
    """Mesma regra no cadastro e na atualização."""
    dados = corpo_json()
    if not dados:
        raise ValidationError("Dados inválidos")
    for campo, mensagem in (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"),
                            ("estoque", "Estoque é obrigatório")):
        if campo not in dados:
            raise ValidationError(mensagem)
    produto = {
        "nome": dados["nome"],
        "descricao": dados.get("descricao", ""),
        "preco": dados["preco"],
        "estoque": dados["estoque"],
        "categoria": dados.get("categoria", CATEGORIA_PADRAO),
    }
    if not isinstance(produto["nome"], str):
        raise ValidationError("Nome deve ser texto")
    if not isinstance(produto["descricao"], str):
        raise ValidationError("Descrição deve ser texto")
    if not _numero(produto["preco"]):
        raise ValidationError("Preço deve ser numérico")
    if not _inteiro(produto["estoque"]):
        raise ValidationError("Estoque deve ser inteiro")
    if not isinstance(produto["categoria"], str):
        raise ValidationError("Categoria deve ser texto")
    return produto


def _float_param(nome: str) -> float | None:
    valor = request.args.get(nome)
    if not valor:
        return None
    try:
        return float(valor)
    except ValueError:
        raise ValidationError(f"{nome} deve ser numérico") from None


def busca_input() -> dict:
    return {
        "termo": request.args.get("q", ""),
        "categoria": request.args.get("categoria"),
        "preco_min": _float_param("preco_min"),
        "preco_max": _float_param("preco_max"),
    }


def _texto(dados: dict, campo: str) -> str:
    valor = dados.get(campo, "")
    if not isinstance(valor, str):
        raise ValidationError(f"{campo} deve ser texto")
    return valor


def usuario_input() -> dict:
    dados = corpo_json()
    if not dados:
        raise ValidationError("Dados inválidos")
    return {"nome": _texto(dados, "nome"), "email": _texto(dados, "email"), "senha": _texto(dados, "senha")}


def login_input() -> dict:
    dados = corpo_json() or {}
    return {"email": _texto(dados, "email"), "senha": _texto(dados, "senha")}


def pedido_input() -> dict:
    dados = corpo_json()
    if not dados:
        raise ValidationError("Dados inválidos")
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if usuario_id is not None and not _inteiro(usuario_id):
        raise ValidationError("Usuario ID deve ser inteiro")
    if not isinstance(itens, list):
        raise ValidationError("Itens deve ser uma lista")
    for item in itens:
        if not (isinstance(item, dict) and _inteiro(item.get("produto_id"))
                and _inteiro(item.get("quantidade"))):
            raise ValidationError("Cada item precisa de produto_id e quantidade inteiros")
    return {"usuario_id": usuario_id, "itens": itens}


def status_input() -> str:
    return _texto(corpo_json() or {}, "status")
