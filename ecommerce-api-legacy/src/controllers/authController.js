const { UnauthorizedError } = require('../models/errors');

class AuthController {
    constructor({ users, verifyPassword, tokens }) {
        Object.assign(this, { users, verifyPassword, tokens });
    }

    async login({ email, password }) {
        const user = await this.users.findCredentialsByEmail(email);
        const valid = user ? await this.verifyPassword(password, user.passwordHash) : false;
        if (!valid) throw new UnauthorizedError('Credenciais inválidas');
        return { token: this.tokens.issue({ id: user.id, role: user.role }) };
    }
}

module.exports = { AuthController };
