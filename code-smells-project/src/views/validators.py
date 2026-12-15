"""Validação de formato e tipo da entrada HTTP. Invariantes de domínio ficam nos models."""
import re

from flask import request

from models.constantes import CATEGORIA_PADRAO
from models.errors import ValidacaoError

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def corpo_json():
    dados = request.get_json(silent=True)
    return dados if isinstance(dados, dict) else None


def _numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _inteiro(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def produto(dados):
    """Mesma regra para create e update. Devolve os campos normalizados."""
    if not dados:
        raise ValidacaoError("Dados inválidos")
    if "nome" not in dados:
        raise ValidacaoError("Nome é obrigatório")
    if "preco" not in dados:
        raise ValidacaoError("Preço é obrigatório")
    if "estoque" not in dados:
        raise ValidacaoError("Estoque é obrigatório")
    nome, descricao = dados["nome"], dados.get("descricao", "")
    preco, estoque = dados["preco"], dados["estoque"]
    categoria = dados.get("categoria", CATEGORIA_PADRAO)
    if not isinstance(nome, str):
        raise ValidacaoError("Nome deve ser texto")
    if not isinstance(descricao, str):
        raise ValidacaoError("Descrição deve ser texto")
    if not _numero(preco):
        raise ValidacaoError("Preço deve ser numérico")
    if not _inteiro(estoque):
        raise ValidacaoError("Estoque deve ser inteiro")
    if not isinstance(categoria, str):
        raise ValidacaoError("Categoria deve ser texto")
    return nome, descricao, preco, estoque, categoria


def preco_query(nome):
    valor = request.args.get(nome, None)
    if not valor:
        return None
    try:
        return float(valor)
    except ValueError:
        raise ValidacaoError(f"{nome} deve ser numérico")


def cadastro_usuario(dados):
    if not dados:
        raise ValidacaoError("Dados inválidos")
    nome, email, senha = dados.get("nome", ""), dados.get("email", ""), dados.get("senha", "")
    if not all(isinstance(v, str) for v in (nome, email, senha)):
        raise ValidacaoError("Nome, email e senha devem ser texto")
    if not nome or not email or not senha:
        raise ValidacaoError("Nome, email e senha são obrigatórios")
    if not _EMAIL.match(email):
        raise ValidacaoError("Email inválido")
    return nome, email, senha


def credenciais(dados):
    dados = dados or {}
    email, senha = dados.get("email", ""), dados.get("senha", "")
    if not isinstance(email, str) or not isinstance(senha, str) or not email or not senha:
        raise ValidacaoError("Email e senha são obrigatórios")
    return email, senha


def pedido(dados):
    if not dados:
        raise ValidacaoError("Dados inválidos")
    usuario_id, itens = dados.get("usuario_id"), dados.get("itens", [])
    if not usuario_id:
        raise ValidacaoError("Usuario ID é obrigatório")
    if not _inteiro(usuario_id):
        raise ValidacaoError("Usuario ID deve ser inteiro")
    if not itens:
        raise ValidacaoError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidacaoError("Itens deve ser uma lista")
    normalizados = []
    for item in itens:
        if not isinstance(item, dict) or not _inteiro(item.get("produto_id")):
            raise ValidacaoError("Cada item precisa de produto_id inteiro")
        quantidade = item.get("quantidade")
        if not _inteiro(quantidade) or quantidade <= 0:
            raise ValidacaoError("Quantidade deve ser inteiro maior que zero")
        normalizados.append({"produto_id": item["produto_id"], "quantidade": quantidade})
    return usuario_id, normalizados


def status_pedido(dados):
    status = (dados or {}).get("status", "")
    return status if isinstance(status, str) else ""
