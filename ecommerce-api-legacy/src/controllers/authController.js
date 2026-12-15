const { UnauthorizedError } = require('../models/errors');

const INVALID_CREDENTIALS = 'Credenciais inválidas';

function createAuthController({ users, verifyPassword, tokens }) {
    const issueToken = (user) => tokens.issue({ id: user.id, role: user.role });

    return {
        issueToken,

        // Confere a senha de um usuário já carregado; lança 401 se não confere.
        async authenticate(user, password) {
            if (!user || typeof password !== 'string' || !(await verifyPassword(password, user.pass))) {
                throw new UnauthorizedError(INVALID_CREDENTIALS);
            }
            return user;
        },

        async login({ email, password }) {
            const user = await this.authenticate(await users.findByEmail(email), password);
            return { token: issueToken(user) };
        },
    };
}

module.exports = { createAuthController };
