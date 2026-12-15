const { ROLES, PASSWORD_MIN_LENGTH, PASSWORD_MAX_LENGTH } = require('./constants');
const { ValidationError } = require('./errors');

// Regras do usuário (puras: valem para entidade e para o payload do token).
function isAdminRole(role) {
    return role === ROLES.ADMIN;
}

function assertPasswordPolicy(password) {
    if (typeof password !== 'string'
        || password.length < PASSWORD_MIN_LENGTH
        || password.length > PASSWORD_MAX_LENGTH) {
        throw new ValidationError(`pwd deve ter entre ${PASSWORD_MIN_LENGTH} e ${PASSWORD_MAX_LENGTH} caracteres`);
    }
}

function createUserModel(db) {
    return {
        findByEmail(email) {
            return db.get('SELECT id, name, email, pass, role FROM users WHERE email = ?', [email]);
        },
        async create({ name, email, passwordHash, role = ROLES.STUDENT }) {
            const { lastID } = await db.run('INSERT INTO users (name, email, pass, role) VALUES (?, ?, ?, ?)',
                [name, email, passwordHash, role]);
            return lastID;
        },
        async remove(id) {
            const { changes } = await db.run('DELETE FROM users WHERE id = ?', [id]);
            return changes;
        },
    };
}

module.exports = { createUserModel, isAdminRole, assertPasswordPolicy };
