from models.constantes import STATUS_APROVADO, STATUS_CANCELADO, STATUS_INICIAL, STATUS_PEDIDO
from models.errors import ValidacaoError
from models.usuario import garantir_dono_ou_admin


class PedidoController:
    def __init__(self, repo, notificador):
        self.repo = repo
        self.notificador = notificador

    def criar(self, ator, usuario_id, itens):
        garantir_dono_ou_admin(ator, usuario_id)
        pedido_id, total = self.repo.criar(usuario_id, itens, STATUS_INICIAL)
        self.notificador.pedido_criado(pedido_id, usuario_id)
        return {"pedido_id": pedido_id, "total": total}

    def listar(self):
        return self.repo.listar()

    def listar_do_usuario(self, usuario_id):
        return self.repo.listar(usuario_id)

    def atualizar_status(self, pedido_id, novo_status):
        if novo_status not in STATUS_PEDIDO:
            raise ValidacaoError("Status inválido")
        self.repo.atualizar_status(pedido_id, novo_status)
        if novo_status == STATUS_APROVADO:
            self.notificador.pedido_aprovado(pedido_id)
        if novo_status == STATUS_CANCELADO:
            self.notificador.pedido_cancelado(pedido_id)
