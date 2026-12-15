from models.constantes import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE
from models.pedido import calcular_desconto


class RelatorioController:
    def __init__(self, pedido_repo):
        self.pedido_repo = pedido_repo

    def vendas(self):
        total_pedidos, faturamento, pendentes, aprovados, cancelados = self.pedido_repo.resumo_vendas(
            STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO
        )
        if faturamento is None:
            faturamento = 0
        desconto = calcular_desconto(faturamento)
        return {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, 2),
            "desconto_aplicavel": round(desconto, 2),
            "faturamento_liquido": round(faturamento - desconto, 2),
            "pedidos_pendentes": pendentes,
            "pedidos_aprovados": aprovados,
            "pedidos_cancelados": cancelados,
            "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
        }
