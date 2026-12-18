"""Validação de formato da entrada HTTP. Invariantes de domínio ficam nos models."""
import math
import re

from flask import request

from models.constantes import CATEGORIA_PADRAO, INTEIRO_MAX, QUANTIDADE_MIN
from models.errors import ValidationError

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
LIMITE_PADRAO = 100
LIMITE_MAXIMO = 500


def _eh_numero(valor) -> bool:
    """Número finito dentro da faixa gravável: rejeita bool, NaN, ±Infinity e valores acima de INTEIRO_MAX."""
    return (isinstance(valor, (int, float)) and not isinstance(valor, bool)
            and math.isfinite(valor) and abs(valor) <= INTEIRO_MAX)


def _eh_inteiro(valor) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool) and abs(valor) <= INTEIRO_MAX


def corpo_json(mensagem: str = "Dados inválidos") -> dict:
    dados = request.get_json(silent=True)
    if not dados or not isinstance(dados, dict):
        raise ValidationError(mensagem)
    return dados


def validar_produto(dados: dict) -> tuple:
    for campo, mensagem in (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"), ("estoque", "Estoque é obrigatório")):
        if campo not in dados:
            raise ValidationError(mensagem)
    nome, preco, estoque = dados["nome"], dados["preco"], dados["estoque"]
    descricao, categoria = dados.get("descricao", ""), dados.get("categoria", CATEGORIA_PADRAO)
    if not isinstance(nome, str):
        raise ValidationError("Nome deve ser texto")
    if not isinstance(descricao, str):
        raise ValidationError("Descrição deve ser texto")
    if not isinstance(categoria, str):
        raise ValidationError("Categoria deve ser texto")
    if not _eh_numero(preco):
        raise ValidationError("Preço deve ser numérico")
    if not _eh_inteiro(estoque):
        raise ValidationError("Estoque deve ser inteiro")
    return nome, descricao, preco, estoque, categoria


def _float_opcional(nome: str):
    valor = request.args.get(nome, None)
    if not valor:
        return valor
    try:
        numero = float(valor)
    except ValueError:
        raise ValidationError(f"{nome} deve ser numérico")
    if not math.isfinite(numero):  # float() aceita "nan" e "inf"
        raise ValidationError(f"{nome} deve ser numérico")
    return numero


def validar_busca() -> tuple:
    return (request.args.get("q", ""), request.args.get("categoria", None),
            _float_opcional("preco_min"), _float_opcional("preco_max"))


def validar_cadastro(dados: dict) -> tuple:
    nome, email, senha = dados.get("nome", ""), dados.get("email", ""), dados.get("senha", "")
    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")
    if not all(isinstance(v, str) for v in (nome, email, senha)):
        raise ValidationError("Nome, email e senha devem ser texto")
    if not _EMAIL.match(email):
        raise ValidationError("Email inválido")
    return nome, email, senha


def validar_login() -> tuple:
    dados = corpo_json("Email e senha são obrigatórios")
    email, senha = dados.get("email", ""), dados.get("senha", "")
    if not email or not senha or not isinstance(email, str) or not isinstance(senha, str):
        raise ValidationError("Email e senha são obrigatórios")
    return email, senha


def validar_pedido(dados: dict) -> tuple:
    usuario_id, itens = dados.get("usuario_id"), dados.get("itens", [])
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not _eh_inteiro(usuario_id):
        raise ValidationError("Usuario ID deve ser inteiro")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise ValidationError("Itens devem ser uma lista")
    normalizados = []
    for item in itens:
        if not isinstance(item, dict) or "produto_id" not in item or "quantidade" not in item:
            raise ValidationError("Cada item precisa de produto_id e quantidade")
        if not _eh_inteiro(item["produto_id"]):
            raise ValidationError("produto_id deve ser inteiro")
        if not _eh_inteiro(item["quantidade"]) or item["quantidade"] < QUANTIDADE_MIN:
            raise ValidationError(f"Quantidade deve ser um inteiro maior ou igual a {QUANTIDADE_MIN}")
        normalizados.append({"produto_id": item["produto_id"], "quantidade": item["quantidade"]})
    return usuario_id, normalizados


def validar_status() -> str:
    dados = request.get_json(silent=True)
    status = dados.get("status", "") if isinstance(dados, dict) else ""
    if not isinstance(status, str):
        raise ValidationError("Status inválido")
    return status


def _inteiro_arg(nome: str, padrao: int, minimo: int, maximo: int | None = None) -> int:
    valor = request.args.get(nome, None)
    if valor is None or valor == "":
        return padrao
    try:
        numero = int(valor)
    except ValueError:
        raise ValidationError(f"{nome} deve ser inteiro")
    maximo = INTEIRO_MAX if maximo is None else maximo
    if numero < minimo or numero > maximo:
        raise ValidationError(f"{nome} deve ser entre {minimo} e {maximo}")
    return numero


def validar_paginacao() -> tuple[int, int]:
    return _inteiro_arg("limit", LIMITE_PADRAO, 1, LIMITE_MAXIMO), _inteiro_arg("offset", 0, 0)
