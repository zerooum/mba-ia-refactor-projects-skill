"""Casos de uso de pedido: criação com baixa de estoque, consulta e mudança de status."""
from models.constantes import STATUS_APROVADO, STATUS_CANCELADO, STATUS_INICIAL
from models.errors import NotFoundError, ValidationError
from models.pedido import ItemPedido, Pedido, calcular_total


class PedidoController:
    def __init__(self, pedidos, produtos, usuarios, notificador):
        self.pedidos = pedidos
        self.produtos = produtos
        self.usuarios = usuarios
        self.notificador = notificador

    def criar(self, usuario_id: int, itens: list[dict]) -> dict:
        if self.usuarios.buscar_por_id(usuario_id) is None:
            raise ValidationError("Usuário não encontrado")
        produtos = self.produtos.buscar_por_ids([item["produto_id"] for item in itens])
        linhas = []
        for item in itens:
            produto = produtos.get(item["produto_id"])
            if produto is None:
                raise ValidationError(f"Produto {item['produto_id']} não encontrado")
            if produto.estoque < item["quantidade"]:
                raise ValidationError(f"Estoque insuficiente para {produto.nome}")
            linhas.append(ItemPedido(produto.id, produto.nome, item["quantidade"], produto.preco))
        total = calcular_total(linhas)
        pedido_id = self.pedidos.criar(usuario_id, STATUS_INICIAL, total, linhas)
        self.notificador.pedido_criado(pedido_id, usuario_id)
        return {"pedido_id": pedido_id, "total": total}

    def listar(self, usuario_id: int | None = None, limite: int = -1, offset: int = 0) -> list[Pedido]:
        return self.pedidos.listar(usuario_id, limite, offset)

    def atualizar_status(self, pedido_id: int, status: str) -> None:
        if not Pedido.status_valido(status):
            raise ValidationError("Status inválido")
        if not self.pedidos.atualizar_status(pedido_id, status):
            raise NotFoundError("Pedido não encontrado")
        if status == STATUS_APROVADO:
            self.notificador.pedido_aprovado(pedido_id)
        if status == STATUS_CANCELADO:
            self.notificador.pedido_cancelado(pedido_id)
