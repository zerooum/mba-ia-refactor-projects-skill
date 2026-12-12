class UserController {
    constructor({ db, users }) {
        this.db = db;
        this.users = users;
    }

    remove(id) {
        return this.db.transaction(() => this.users.deleteById(id));
    }
}

module.exports = { UserController };
