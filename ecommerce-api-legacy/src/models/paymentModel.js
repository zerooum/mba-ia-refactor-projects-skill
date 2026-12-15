const { PAYMENT_STATUS } = require('./constants');

// Regra única: só pagamento PAID conta como aprovado/receita.
function isPaid(status) {
    return status === PAYMENT_STATUS.PAID;
}

function createPaymentModel(db) {
    return {
        async create({ enrollmentId, amount, status }) {
            const { lastID } = await db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
                [enrollmentId, amount, status]);
            return lastID;
        },
    };
}

module.exports = { createPaymentModel, isPaid };
