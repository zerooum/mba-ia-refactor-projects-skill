const { DomainError } = require('../models/errors');
const { logger } = require('../infra/logger');

function notFound(req, res) {
    res.status(404).json({ error: 'Rota não encontrada' });
}

// Express reconhece middleware de erro pelos 4 parâmetros: `next` precisa existir.
// eslint-disable-next-line no-unused-vars
function errorHandler(err, req, res, next) {
    if (err instanceof DomainError) {
        return res.status(err.status).json({ error: err.message });
    }
    if (err.type === 'entity.parse.failed') {
        return res.status(400).json({ error: 'JSON inválido' });
    }
    if (Number.isInteger(err.status) && err.status >= 400 && err.status < 500) {
        return res.status(err.status).json({ error: 'Requisição inválida' });
    }
    logger.error(`erro não tratado em ${req.method} ${req.path}`, err);
    return res.status(500).json({ error: 'Erro interno' });
}

module.exports = { notFound, errorHandler };
