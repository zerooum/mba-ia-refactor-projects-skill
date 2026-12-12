const { ROLES } = require('./constants');

class UserModel {
    constructor(db) {
        this.db = db;
    }

    findByEmail(email) {
        return this.db.get('SELECT id FROM users WHERE email = ?', [email]);
    }

    async findCredentialsByEmail(email) {
        const row = await this.db.get('SELECT id, pass, role FROM users WHERE email = ?', [email]);
        return row ? { id: row.id, role: row.role, passwordHash: row.pass } : undefined;
    }

    async create({ name, email, passwordHash, role = ROLES.STUDENT }) {
        const { lastID } = await this.db.run(
            'INSERT INTO users (name, email, pass, role) VALUES (?, ?, ?, ?)', [name, email, passwordHash, role]);
        return lastID;
    }

    deleteById(id) {
        return this.db.run('DELETE FROM users WHERE id = ?', [id]);
    }
}

module.exports = { UserModel };
