function createFinancialReportController({ financialReport }) {
    return {
        getReport() {
            return financialReport.build();
        },
    };
}

module.exports = { createFinancialReportController };
