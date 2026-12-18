"""Entidade → JSON público. O que sai da API é decidido aqui."""


def produto_dict(p) -> dict:
    return {
        "id": p.id, "nome": p.nome, "descricao": p.descricao, "preco": p.preco,
        "estoque": p.estoque, "categoria": p.categoria, "ativo": p.ativo, "criado_em": p.criado_em,
    }


def usuario_publico(u) -> dict:
    return {"id": u.id, "nome": u.nome, "email": u.email, "tipo": u.tipo, "criado_em": u.criado_em}


def usuario_login(u) -> dict:
    return {"id": u.id, "nome": u.nome, "email": u.email, "tipo": u.tipo}


def item_pedido_dict(i) -> dict:
    return {
        "produto_id": i.produto_id, "produto_nome": i.produto_nome,
        "quantidade": i.quantidade, "preco_unitario": i.preco_unitario,
    }


def pedido_dict(p) -> dict:
    return {
        "id": p.id, "usuario_id": p.usuario_id, "status": p.status, "total": p.total,
        "criado_em": p.criado_em, "itens": [item_pedido_dict(i) for i in p.itens],
    }
