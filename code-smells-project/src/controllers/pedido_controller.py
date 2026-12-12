from models.constantes import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PEDIDO
from models.errors import ValidationError
from models.pedido import ItemPedido, Pedido


class PedidoController:
    def __init__(self, pedidos, produtos, notificador):
        self.pedidos = pedidos
        self.produtos = produtos
        self.notificador = notificador

    def criar(self, usuario_id: int, itens: list[dict]) -> dict:
        if not usuario_id:
            raise ValidationError("Usuario ID é obrigatório")
        if not itens:
            raise ValidationError("Pedido deve ter pelo menos 1 item")
        if any(item["quantidade"] <= 0 for item in itens):
            raise ValidationError("Quantidade deve ser maior que zero")

        catalogo = self.produtos.buscar_por_ids([item["produto_id"] for item in itens])
        total = 0
        itens_pedido = []
        for item in itens:
            produto = catalogo.get(item["produto_id"])
            if produto is None:
                raise ValidationError(f"Produto {item['produto_id']} não encontrado")
            if produto.estoque < item["quantidade"]:
                raise ValidationError(f"Estoque insuficiente para {produto.nome}")
            total += produto.preco * item["quantidade"]
            itens_pedido.append(ItemPedido(produto.id, item["quantidade"], produto.preco, produto.nome))

        pedido_id = self.pedidos.criar(usuario_id, itens_pedido, total)
        self.notificador.pedido_criado(pedido_id, usuario_id)
        return {"pedido_id": pedido_id, "total": total}

    def listar(self, usuario_id: int | None = None) -> list[Pedido]:
        return self.pedidos.listar(usuario_id)

    def atualizar_status(self, pedido_id: int, status: str) -> None:
        if status not in STATUS_PEDIDO:
            raise ValidationError("Status inválido")
        self.pedidos.atualizar_status(pedido_id, status)
        if status == STATUS_APROVADO:
            self.notificador.pedido_aprovado(pedido_id)
        if status == STATUS_CANCELADO:
            self.notificador.pedido_cancelado(pedido_id)
