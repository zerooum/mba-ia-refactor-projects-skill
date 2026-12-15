const crypto = require('node:crypto');
const { UnauthorizedError } = require('../models/errors');

// Token HMAC-SHA256 assinado com segredo de env, com expiração.
const encode = (obj) => Buffer.from(JSON.stringify(obj)).toString('base64url');
const sign = (data, secret) => crypto.createHmac('sha256', secret).update(data).digest('base64url');

function createTokenService({ secret, ttlSeconds }) {
    if (!secret) throw new Error('token: segredo ausente');
    return {
        issue(payload) {
            const body = encode({ ...payload, exp: Math.floor(Date.now() / 1000) + ttlSeconds });
            return `${body}.${sign(body, secret)}`;
        },
        verify(token) {
            const [body, signature] = String(token).split('.');
            if (!body || !signature) throw new UnauthorizedError('Token inválido');
            const expected = sign(body, secret);
            if (signature.length !== expected.length
                || !crypto.timingSafeEqual(Buffer.from(signature), Buffer.from(expected))) {
                throw new UnauthorizedError('Token inválido');
            }
            const data = JSON.parse(Buffer.from(body, 'base64url').toString());
            if (data.exp < Date.now() / 1000) throw new UnauthorizedError('Token expirado');
            return data;
        },
    };
}

module.exports = { createTokenService };
