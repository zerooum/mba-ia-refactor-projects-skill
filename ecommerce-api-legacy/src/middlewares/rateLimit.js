const { DomainError } = require('../models/errors');

class TooManyRequestsError extends DomainError {
    constructor() { super('Muitas requisições, tente novamente em instantes', 429); }
}

/** Janela fixa por IP, em memória. Uma instância por rota protegida. */
function rateLimit({ max, windowMs }) {
    const hits = new Map();

    return (req, res, next) => {
        const now = Date.now();
        if (hits.size > 10000) {
            for (const [key, entry] of hits) {
                if (entry.resetAt <= now) hits.delete(key);
            }
        }

        const key = req.ip;
        let entry = hits.get(key);
        if (!entry || entry.resetAt <= now) {
            entry = { count: 0, resetAt: now + windowMs };
            hits.set(key, entry);
        }
        entry.count += 1;

        if (entry.count > max) {
            res.set('Retry-After', String(Math.ceil((entry.resetAt - now) / 1000)));
            return next(new TooManyRequestsError());
        }
        return next();
    };
}

module.exports = { rateLimit };
