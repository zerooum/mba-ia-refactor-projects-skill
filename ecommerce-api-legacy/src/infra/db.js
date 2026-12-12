const sqlite3 = require('sqlite3');

/**
 * Conexão SQLite promisificada. Com ":memory:" só existe uma conexão, então
 * transações são serializadas por uma fila: duas requisições nunca abrem
 * BEGIN ao mesmo tempo, e toda escrita do runtime passa por transaction().
 */
function createDb(filename) {
    const conn = new sqlite3.Database(filename);

    const run = (sql, params = []) => new Promise((resolve, reject) => {
        // function (não arrow): o driver entrega lastID/changes em `this`
        conn.run(sql, params, function onRun(err) {
            if (err) return reject(err);
            return resolve({ lastID: this.lastID, changes: this.changes });
        });
    });

    const get = (sql, params = []) => new Promise((resolve, reject) => {
        conn.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });

    const all = (sql, params = []) => new Promise((resolve, reject) => {
        conn.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });

    const exec = (sql) => new Promise((resolve, reject) => {
        conn.exec(sql, (err) => (err ? reject(err) : resolve()));
    });

    const close = () => new Promise((resolve, reject) => {
        conn.close((err) => (err ? reject(err) : resolve()));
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
                try {
                    await run('ROLLBACK');
                } catch (rollbackErr) {
                    err.rollbackError = rollbackErr;
                }
                throw err;
            }
        });
        queue = result.then(() => undefined, () => undefined);
        return result;
    }

    return { run, get, all, exec, close, transaction };
}

module.exports = { createDb };
