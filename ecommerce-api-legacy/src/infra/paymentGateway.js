const { PAYMENT_STATUS } = require('../models/constants');

// Gateway simulado: cartões iniciados em 4 são aprovados.
const APPROVED_CARD_PREFIX = '4';
const VISIBLE_CARD_DIGITS = 4;

function maskCard(card) {
    return `****${String(card).slice(-VISIBLE_CARD_DIGITS)}`;
}

function createPaymentGateway({ apiKey, logger }) {
    if (!apiKey) throw new Error('payment gateway: apiKey ausente');
    return {
        async charge({ card, amount }) {
            logger.info(`Processando pagamento de ${amount} no cartão ${maskCard(card)}`);
            const status = String(card).startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
            return { status };
        },
    };
}

module.exports = { createPaymentGateway, maskCard };
