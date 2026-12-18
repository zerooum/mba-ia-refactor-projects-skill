"""Constantes de domínio: cada valor existe uma vez só."""

VERSAO = "1.0.0"

CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"
NOME_PRODUTO_MIN = 2
NOME_PRODUTO_MAX = 200

STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_CANCELADO = "cancelado"
STATUS_PEDIDO = (STATUS_PENDENTE, STATUS_APROVADO, "enviado", "entregue", STATUS_CANCELADO)
STATUS_INICIAL = STATUS_PENDENTE

# (faturamento mínimo exclusivo, taxa de desconto), da maior faixa para a menor
FAIXAS_DESCONTO = (
    (10_000, 0.10),
    (5_000, 0.05),
    (1_000, 0.02),
)

TIPO_ADMIN = "admin"
TIPO_CLIENTE = "cliente"
SENHA_MIN_LEN = 8
QUANTIDADE_MIN = 1

# maior inteiro que o SQLite grava (INTEGER de 64 bits); acima disso o driver levanta OverflowError
INTEIRO_MAX = 2**63 - 1
