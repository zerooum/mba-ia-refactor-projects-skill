"""O que sai na resposta HTTP. Allowlist de campos: campo novo no model não vaza por acidente."""
from models.pedido import Pedido
from models.produto import Produto
from models.usuario import Usuario

PRODUTO_SEM_NOME = "Desconhecido"


def produto(p: Produto) -> dict:
    return {"id": p.id, "nome": p.nome, "descricao": p.descricao, "preco": p.preco,
            "estoque": p.estoque, "categoria": p.categoria, "ativo": p.ativo, "criado_em": p.criado_em}


def usuario(u: Usuario) -> dict:
    return {"id": u.id, "nome": u.nome, "email": u.email, "tipo": u.tipo, "criado_em": u.criado_em}


def usuario_login(u: Usuario) -> dict:
    return {"id": u.id, "nome": u.nome, "email": u.email, "tipo": u.tipo}


def pedido(p: Pedido) -> dict:
    return {
        "id": p.id,
        "usuario_id": p.usuario_id,
        "status": p.status,
        "total": p.total,
        "criado_em": p.criado_em,
        "itens": [
            {"produto_id": i.produto_id,
             "produto_nome": i.produto_nome or PRODUTO_SEM_NOME,
             "quantidade": i.quantidade,
             "preco_unitario": i.preco_unitario}
            for i in p.itens
        ],
    }
