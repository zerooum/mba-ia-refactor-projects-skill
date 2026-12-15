function createUserController({ db, users }) {
    return {
        remove(id) {
            return db.transaction(() => users.remove(id));
        },
    };
}

module.exports = { createUserController };
