from models.constantes import calcular_desconto


class RelatorioController:
    def __init__(self, pedidos):
        self.pedidos = pedidos

    def vendas(self) -> dict:
        r = self.pedidos.resumo_vendas()
        faturamento = r["faturamento"]
        total_pedidos = r["total_pedidos"]
        desconto = calcular_desconto(faturamento)
        return {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, 2),
            "desconto_aplicavel": round(desconto, 2),
            "faturamento_liquido": round(faturamento - desconto, 2),
            "pedidos_pendentes": r["pendentes"],
            "pedidos_aprovados": r["aprovados"],
            "pedidos_cancelados": r["cancelados"],
            "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
        }
