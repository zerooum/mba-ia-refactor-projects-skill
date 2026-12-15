// Janela fixa por IP, em memória, com limite de chaves (sem crescimento ilimitado).
const MAX_TRACKED_KEYS = 10000;

function createRateLimiter({ windowMs, max }) {
    const hits = new Map();

    const prune = (now) => {
        for (const [key, entry] of hits) if (entry.resetAt <= now) hits.delete(key);
    };

    return (req, res, next) => {
        const now = Date.now();
        if (hits.size >= MAX_TRACKED_KEYS) prune(now);

        const key = req.ip;
        let entry = hits.get(key);
        if (!entry || entry.resetAt <= now) {
            entry = { count: 0, resetAt: now + windowMs };
            hits.set(key, entry);
        }
        entry.count += 1;

        if (entry.count > max) {
            res.set('Retry-After', String(Math.ceil((entry.resetAt - now) / 1000)));
            return res.status(429).send('Muitas requisições');
        }
        return next();
    };
}

module.exports = { createRateLimiter };
