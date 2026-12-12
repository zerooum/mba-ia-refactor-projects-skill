class FinancialReportModel {
    constructor(db) {
        this.db = db;
    }

    /**
     * Uma linha por matrícula (ou uma linha com campos nulos para curso sem matrícula),
     * no lugar de 1 + C + 2E queries. O pagamento considerado é o primeiro da matrícula,
     * como o `db.get` original fazia.
     */
    listCourseEnrollments() {
        return this.db.all(`
            SELECT c.id      AS course_id,
                   c.title   AS course_title,
                   e.id      AS enrollment_id,
                   u.name    AS student_name,
                   p.id      AS payment_id,
                   p.amount  AS payment_amount,
                   p.status  AS payment_status
              FROM courses c
              LEFT JOIN enrollments e ON e.course_id = c.id
              LEFT JOIN users u       ON u.id = e.user_id
              LEFT JOIN payments p    ON p.id = (SELECT MIN(p2.id) FROM payments p2 WHERE p2.enrollment_id = e.id)
             ORDER BY c.id, e.id`);
    }
}

module.exports = { FinancialReportModel };
