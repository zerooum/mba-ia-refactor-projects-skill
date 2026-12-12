const { hashPassword } = require('./password');
const { PAYMENT_STATUS, ROLES, COURSE_ACTIVE } = require('../models/constants');

async function seed(db, { adminPassword }) {
    const existing = await db.get('SELECT COUNT(*) AS total FROM users');
    if (existing.total > 0) return;

    const adminHash = await hashPassword(adminPassword);
    await db.transaction(async () => {
        await db.run('INSERT INTO users (name, email, pass, role) VALUES (?, ?, ?, ?)',
            ['Leonan', 'leonan@fullcycle.com.br', adminHash, ROLES.ADMIN]);
        await db.run('INSERT INTO courses (title, price, active) VALUES (?, ?, ?), (?, ?, ?)',
            ['Clean Architecture', 997.00, COURSE_ACTIVE, 'Docker', 497.00, COURSE_ACTIVE]);
        await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [1, 1]);
        await db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)', [1, 997.00, PAYMENT_STATUS.PAID]);
    });
}

module.exports = { seed };
