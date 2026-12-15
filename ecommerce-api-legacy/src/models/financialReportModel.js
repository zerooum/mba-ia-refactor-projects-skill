const { isPaid } = require('./paymentModel');

const UNKNOWN_STUDENT = 'Unknown';

// 1 query (antes: 1 + C + 2E). Primeiro pagamento de cada matrícula, como o driver antigo (db.get).
const REPORT_SQL = `
    SELECT c.id AS course_id, c.title AS course_title,
           e.id AS enrollment_id, u.name AS student_name,
           p.amount AS payment_amount, p.status AS payment_status
      FROM courses c
      LEFT JOIN enrollments e ON e.course_id = c.id
      LEFT JOIN users u ON u.id = e.user_id
      LEFT JOIN payments p ON p.id = (SELECT MIN(id) FROM payments WHERE enrollment_id = e.id)
     ORDER BY c.id, e.id
`;

function buildReport(rows) {
    const byCourse = new Map();
    for (const row of rows) {
        if (!byCourse.has(row.course_id)) {
            byCourse.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
        }
        if (row.enrollment_id === null) continue;

        const entry = byCourse.get(row.course_id);
        const hasPayment = row.payment_status !== null;
        if (hasPayment && isPaid(row.payment_status)) entry.revenue += row.payment_amount;
        entry.students.push({
            student: row.student_name ?? UNKNOWN_STUDENT,
            paid: hasPayment ? row.payment_amount : 0,
        });
    }
    return [...byCourse.values()];
}

function createFinancialReportModel(db) {
    return {
        async build() {
            return buildReport(await db.all(REPORT_SQL));
        },
    };
}

module.exports = { createFinancialReportModel };
