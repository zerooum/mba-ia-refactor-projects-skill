const crypto = require('node:crypto');
const { UnauthorizedError } = require('../models/errors');

const encode = (obj) => Buffer.from(JSON.stringify(obj)).toString('base64url');
const sign = (data, secret) => crypto.createHmac('sha256', secret).update(data).digest('base64url');

/** Token HMAC-SHA256 assinado com segredo de env, com expiração. */
class TokenService {
    constructor({ secret, ttlSeconds }) {
        this.secret = secret;
        this.ttlSeconds = ttlSeconds;
    }

    issue({ id, role }) {
        const body = encode({ sub: id, role, exp: Math.floor(Date.now() / 1000) + this.ttlSeconds });
        return `${body}.${sign(body, this.secret)}`;
    }

    verify(token) {
        const [body, signature] = String(token).split('.');
        if (!body || !signature) throw new UnauthorizedError('Token inválido');

        const expected = Buffer.from(sign(body, this.secret));
        const received = Buffer.from(signature);
        if (received.length !== expected.length || !crypto.timingSafeEqual(received, expected)) {
            throw new UnauthorizedError('Token inválido');
        }

        let payload;
        try {
            payload = JSON.parse(Buffer.from(body, 'base64url').toString());
        } catch {
            throw new UnauthorizedError('Token inválido');
        }
        if (typeof payload.exp !== 'number' || payload.exp < Date.now() / 1000) {
            throw new UnauthorizedError('Token expirado');
        }
        return { id: payload.sub, role: payload.role };
    }
}

module.exports = { TokenService };
