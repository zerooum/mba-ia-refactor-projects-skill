const sqlite3 = require('sqlite3');

const settle = () => undefined;

// Conexão única promisificada + transações serializadas (uma por vez na conexão).
function createDb(filename) {
    const raw = new sqlite3.Database(filename);

    const run = (sql, params = []) => new Promise((resolve, reject) => {
        // function (não arrow): o driver expõe lastID/changes em `this`
        raw.run(sql, params, function onRun(err) {
            if (err) return reject(err);
            resolve({ lastID: this.lastID, changes: this.changes });
        });
    });

    const get = (sql, params = []) => new Promise((resolve, reject) => {
        raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });

    const all = (sql, params = []) => new Promise((resolve, reject) => {
        raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });

    const exec = (sql) => new Promise((resolve, reject) => {
        raw.exec(sql, (err) => (err ? reject(err) : resolve()));
    });

    const close = () => new Promise((resolve, reject) => {
        raw.close((err) => (err ? reject(err) : resolve()));
    });

    let queue = Promise.resolve();

    function transaction(work) {
        const result = queue.then(async () => {
            await run('BEGIN IMMEDIATE');
            try {
                const value = await work();
                await run('COMMIT');
                return value;
            } catch (err) {
                await run('ROLLBACK').catch((rollbackErr) => {
                    err.rollbackError = rollbackErr;
                });
                throw err;
            }
        });
        queue = result.then(settle, settle);
        return result;
    }

    return { raw, run, get, all, exec, close, transaction };
}

module.exports = { createDb };
