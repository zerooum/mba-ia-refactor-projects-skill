const { PAYMENT_STATUS } = require('../models/constants');

const APPROVED_CARD_PREFIX = '4';

/** Gateway simulado: aprova cartões que começam com "4" (regra original do checkout). */
class FakePaymentGateway {
    constructor({ apiKey, logger }) {
        this.apiKey = apiKey;
        this.logger = logger;
    }

    charge(card) {
        this.logger.info(`Processando cartão final ${card.slice(-4)}`);
        return card.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
    }
}

module.exports = { FakePaymentGateway };
