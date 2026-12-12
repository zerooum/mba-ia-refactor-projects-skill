const { PAYMENT_STATUS, UNKNOWN_STUDENT } = require('../models/constants');

class FinancialReportController {
    constructor({ financialReports }) {
        this.financialReports = financialReports;
    }

    async build() {
        const rows = await this.financialReports.listCourseEnrollments();
        const byCourse = new Map();

        for (const row of rows) {
            if (!byCourse.has(row.course_id)) {
                byCourse.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
            }
            if (row.enrollment_id === null) continue;

            const courseData = byCourse.get(row.course_id);
            const hasPayment = row.payment_id !== null;
            if (hasPayment && row.payment_status === PAYMENT_STATUS.PAID) {
                courseData.revenue += row.payment_amount;
            }
            courseData.students.push({
                student: row.student_name !== null ? row.student_name : UNKNOWN_STUDENT,
                paid: hasPayment ? row.payment_amount : 0,
            });
        }

        return [...byCourse.values()];
    }
}

module.exports = { FinancialReportController };
