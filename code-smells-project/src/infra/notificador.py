"""Notificações de pedido. Hoje só registram em log; o ponto de troca por email/SMS/push é aqui."""
import logging

log = logging.getLogger(__name__)


class Notificador:
    def pedido_criado(self, pedido_id: int, usuario_id: int) -> None:
        log.info("ENVIANDO EMAIL: Pedido %s criado para usuario %s", pedido_id, usuario_id)
        log.info("ENVIANDO SMS: Seu pedido foi recebido!")
        log.info("ENVIANDO PUSH: Novo pedido recebido pelo sistema")

    def pedido_aprovado(self, pedido_id: int) -> None:
        log.info("NOTIFICAÇÃO: Pedido %s foi aprovado! Preparar envio.", pedido_id)

    def pedido_cancelado(self, pedido_id: int) -> None:
        log.info("NOTIFICAÇÃO: Pedido %s cancelado. Devolver estoque.", pedido_id)
