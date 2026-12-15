const { DomainError } = require('../models/errors');

// Respostas de erro em texto puro, como no contrato original.
function createErrorHandler({ logger }) {
    // 4 argumentos: assinatura de middleware de erro do Express
    // eslint-disable-next-line no-unused-vars
    return function errorHandler(err, req, res, next) {
        if (err instanceof DomainError) return res.status(err.status).send(err.message);
        if (err.type === 'entity.parse.failed') return res.status(400).send('Bad Request');
        if (err.type === 'entity.too.large') return res.status(413).send('Payload Too Large');
        logger.error(`erro não tratado em ${req.method} ${req.path}`, err);
        return res.status(500).send('Erro interno');
    };
}

function notFoundHandler(req, res) {
    res.status(404).send('Rota não encontrada');
}

module.exports = { createErrorHandler, notFoundHandler };
