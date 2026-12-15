const { PAYMENT_STATUS, ROLES } = require('../models/constants');

// Dados iniciais (banco em memória é recriado a cada boot). Senhas vêm do ambiente.
async function seed(db, { studentPassword, adminEmail, adminPassword }, { hashPassword }) {
    const { count } = await db.get('SELECT COUNT(*) AS count FROM users');
    if (count > 0) return;

    const studentHash = await hashPassword(studentPassword);
    const adminHash = await hashPassword(adminPassword);

    await db.transaction(async () => {
        await db.run('INSERT INTO users (name, email, pass, role) VALUES (?, ?, ?, ?)',
            ['Leonan', 'leonan@fullcycle.com.br', studentHash, ROLES.STUDENT]);
        await db.run('INSERT INTO users (name, email, pass, role) VALUES (?, ?, ?, ?)',
            ['Admin', adminEmail, adminHash, ROLES.ADMIN]);
        await db.run('INSERT INTO courses (title, price, active) VALUES (?, ?, ?), (?, ?, ?)',
            ['Clean Architecture', 997.00, 1, 'Docker', 497.00, 1]);
        await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [1, 1]);
        await db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
            [1, 997.00, PAYMENT_STATUS.PAID]);
    });
}

module.exports = { seed };
