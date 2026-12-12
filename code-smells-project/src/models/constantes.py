"""Valores de domínio nomeados. Cada literal de regra existe uma vez só."""

VERSAO_API = "1.0.0"

NOME_PRODUTO_MIN = 2
NOME_PRODUTO_MAX = 200
CATEGORIA_PADRAO = "geral"
CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")

STATUS_PEDIDO = ("pendente", "aprovado", "enviado", "entregue", "cancelado")
STATUS_APROVADO = "aprovado"
STATUS_CANCELADO = "cancelado"

# (faturamento mínimo exclusivo, taxa) — da maior faixa para a menor
FAIXAS_DESCONTO = (
    (10_000, 0.10),
    (5_000, 0.05),
    (1_000, 0.02),
)

SENHA_MIN_LEN = 8
TIPO_ADMIN = "admin"
TIPO_CLIENTE = "cliente"


def calcular_desconto(faturamento: float) -> float:
    for minimo, taxa in FAIXAS_DESCONTO:
        if faturamento > minimo:
            return faturamento * taxa
    return 0
