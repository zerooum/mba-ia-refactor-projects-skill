"""Canal de notificação. Hoje só registra no log; trocar por email/SMS/push é trocar esta classe."""
import logging

logger = logging.getLogger("notificador")


class Notificador:
    def pedido_criado(self, pedido_id: int, usuario_id: int) -> None:
        logger.info("ENVIANDO EMAIL: Pedido %s criado para usuario %s", pedido_id, usuario_id)
        logger.info("ENVIANDO SMS: Seu pedido foi recebido!")
        logger.info("ENVIANDO PUSH: Novo pedido recebido pelo sistema")

    def pedido_aprovado(self, pedido_id: int) -> None:
        logger.info("NOTIFICAÇÃO: Pedido %s foi aprovado! Preparar envio.", pedido_id)

    def pedido_cancelado(self, pedido_id: int) -> None:
        logger.info("NOTIFICAÇÃO: Pedido %s cancelado. Devolver estoque.", pedido_id)
